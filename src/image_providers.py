# SPDX-License-Identifier: MIT
"""Multi-backend image generation adapters (cloud APIs, local servers, local CLI, manual).

All network and subprocess calls are strictly opt-in and never happen at import time.
Uses the Python standard library only (plus Pillow to verify single-frame image output).

Supported providers:
- imagegen     : Agent built-in / MCP image tool (manual handoff, default)
- openai       : OpenAI Images API or OpenAI-compatible remote API (OPENAI_API_KEY)
- gemini       : Google Gemini native image / Imagen API (GEMINI_API_KEY)
- local-openai : Local OpenAI-compatible HTTP server on loopback (sd.cpp, LocalAI, etc.)
- local-comfy  : Local ComfyUI HTTP API on loopback with a user-supplied workflow JSON
- local-a1111  : Local Automatic1111 / Forge WebUI HTTP API on loopback
- local-cmd    : Local CLI / diffusers / sd-cli / mflux command (argv list, no shell)
- manual       : Hand-drawn or externally created artwork imported directly

Security & rights boundaries:
- Cloud APIs require explicit `allow_external_api=True` (--allow-external-api).
- Local HTTP providers default to loopback-only (127.0.0.1 / localhost / ::1).
- Redirects are never followed with credentials.
- API keys are read from local `.env` or environment variables and never logged or saved.
- Generation succeeds only if output bytes decode as a valid single-frame image.
- This module never grants copyright clearance, model-weight licensing, or visual approval.
"""
from __future__ import annotations

import base64
import binascii
from datetime import datetime, timezone
import hashlib
from http.client import HTTPException
import io
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
from typing import Any
from urllib import error as url_error, parse as url_parse, request as url_request

try:
    from PIL import Image
except ImportError:
    Image = None

SUPPORTED_PROVIDERS = (
    "imagegen",
    "openai",
    "gemini",
    "local-openai",
    "local-comfy",
    "local-a1111",
    "local-cmd",
    "manual",
)
EXECUTABLE_PROVIDERS = (
    "openai",
    "gemini",
    "local-openai",
    "local-comfy",
    "local-a1111",
    "local-cmd",
)
EXTERNAL_API_PROVIDERS = frozenset({"openai", "gemini"})
LOCAL_HTTP_PROVIDERS = frozenset({"local-openai", "local-comfy", "local-a1111"})

LOCAL_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
MAX_IMAGE_BYTES = 32 * 1024 * 1024
MAX_JSON_BYTES = 64 * 1024 * 1024

DEFAULT_OPENAI_BASE_URL = "https://api.openai.com/v1"
DEFAULT_OPENAI_MODEL = "gpt-image-1"
DEFAULT_GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash-image"
DEFAULT_LOCAL_OPENAI_URL = "http://127.0.0.1:8000/v1"
DEFAULT_LOCAL_OPENAI_MODEL = "local-image"
DEFAULT_COMFY_URL = "http://127.0.0.1:8188"
DEFAULT_A1111_URL = "http://127.0.0.1:7860"

_MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")
_SAFE_ENV_NAME = re.compile(r"^[A-Z][A-Z0-9_]{1,63}$")


class _NoRedirect(url_request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _read_dotenv_var(var_name: str, env_file: Path | None = None) -> str:
    """Read one variable from project `.env` without mutating os.environ."""
    if not _SAFE_ENV_NAME.fullmatch(var_name):
        raise ValueError("Invalid environment variable name")
    path = LOCAL_ENV_FILE if env_file is None else Path(env_file)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return ""
    except (OSError, UnicodeError):
        raise ValueError("Local .env credential file cannot be read") from None
    found = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        name, separator, value = line.partition("=")
        if name.strip() != var_name:
            continue
        if not separator:
            raise ValueError(f"Local .env assignment for {var_name} is invalid")
        if found is not None:
            raise ValueError(f"Local .env assignment for {var_name} is duplicated")
        value = value.strip()
        if value.startswith(("'", '"')):
            end = value.find(value[0], 1)
            if end < 0 or (value[end + 1:].strip() and not value[end + 1:].lstrip().startswith("#")):
                raise ValueError(f"Local .env assignment for {var_name} is invalid")
            value = value[1:end]
        else:
            value = re.split(r"\s+#", value, maxsplit=1)[0]
        found = value.strip()
    return found or ""


def _resolve_secret(var_name: str, *, required: bool = True, env_file: Path | None = None) -> str:
    value = _read_dotenv_var(var_name, env_file=env_file) or (os.environ.get(var_name) or "").strip()
    if not value:
        if required:
            raise ValueError(f"Missing required credential: set {var_name} in .env or environment")
        return ""
    if re.fullmatch(r"YOUR_[A-Z0-9_]+", value) or any(ord(ch) < 33 or ord(ch) > 126 for ch in value):
        raise ValueError(f"Credential {var_name} is a placeholder or contains invalid characters")
    return value


def _is_loopback_host(hostname: str | None) -> bool:
    if not hostname:
        return False
    lowered = hostname.strip().lower().rstrip(".")
    if lowered == "localhost":
        return True
    try:
        return ipaddress.ip_address(lowered).is_loopback
    except ValueError:
        return False


def _validate_base_url(base_url: str, *, loopback_only: bool) -> str:
    if not isinstance(base_url, str) or not base_url.strip():
        raise ValueError("base_url must be a nonempty URL")
    cleaned = base_url.strip().rstrip("/")
    parsed = url_parse.urlsplit(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("base_url must use http:// or https:// with a valid hostname")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("base_url must not contain embedded credentials, query strings, or fragments")
    is_loopback = _is_loopback_host(parsed.hostname)
    if loopback_only and not is_loopback:
        raise ValueError(
            "Local image server URL must target loopback (127.0.0.1/localhost/::1); "
            "pass --allow-remote-local only if you explicitly intend to send data to another host"
        )
    if not is_loopback and parsed.scheme != "https":
        raise ValueError("Non-loopback image endpoints must use https://")
    return cleaned


def _validate_timeout(timeout: float) -> float:
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be a finite positive number")
    return float(timeout)


def _validate_dimensions(width: int, height: int) -> tuple[int, int]:
    for label, value in (("width", width), ("height", height)):
        if type(value) is not int or not 256 <= value <= 4096:
            raise ValueError(f"{label} must be an integer between 256 and 4096")
    return width, height


def _validate_model(model: str) -> str:
    if not isinstance(model, str) or not _MODEL_RE.fullmatch(model.strip()):
        raise ValueError("model must be a safe non-empty model identifier")
    return model.strip()


def _http_json(
    method: str,
    url: str,
    payload: dict[str, Any] | None = None,
    *,
    headers: dict[str, str] | None = None,
    timeout: float = 120.0,
) -> dict[str, Any]:
    _validate_timeout(timeout)
    data = None
    request_headers = {"Accept": "application/json", **(headers or {})}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
        request_headers["Content-Type"] = "application/json"
    req = url_request.Request(url, data=data, headers=request_headers, method=method)
    try:
        with url_request.build_opener(_NoRedirect).open(req, timeout=timeout) as response:
            status = response.status
            body = response.read(MAX_JSON_BYTES + 1)
    except url_error.HTTPError as failure:
        status = failure.code
        failure.close()
        raise ValueError(f"Image provider returned HTTP {status}") from None
    except (url_error.URLError, OSError, TimeoutError, HTTPException):
        raise ValueError("Image provider connection failed or timed out") from None
    if status != 200:
        raise ValueError(f"Image provider returned HTTP {status}")
    if len(body) > MAX_JSON_BYTES:
        raise ValueError("Image provider JSON response exceeds size limit")
    try:
        result = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeError):
        raise ValueError("Image provider returned invalid JSON") from None
    if not isinstance(result, dict):
        raise ValueError("Image provider returned a non-object JSON response")
    return result


def _http_bytes(url: str, *, headers: dict[str, str] | None = None, timeout: float = 120.0) -> bytes:
    _validate_timeout(timeout)
    req = url_request.Request(url, headers=headers or {}, method="GET")
    try:
        with url_request.build_opener(_NoRedirect).open(req, timeout=timeout) as response:
            status = response.status
            body = response.read(MAX_IMAGE_BYTES + 1)
    except url_error.HTTPError as failure:
        status = failure.code
        failure.close()
        raise ValueError(f"Image download returned HTTP {status}") from None
    except (url_error.URLError, OSError, TimeoutError, HTTPException):
        raise ValueError("Image download connection failed or timed out") from None
    if status != 200:
        raise ValueError(f"Image download returned HTTP {status}")
    if not body or len(body) > MAX_IMAGE_BYTES:
        raise ValueError("Downloaded image is empty or exceeds 32 MiB limit")
    return body


def _decode_base64_image(encoded: str) -> bytes:
    if not isinstance(encoded, str) or not encoded.strip():
        raise ValueError("Provider returned empty base64 image data")
    cleaned = encoded.strip()
    if "," in cleaned and cleaned.lower().startswith("data:image/"):
        cleaned = cleaned.split(",", 1)[1]
    try:
        raw = base64.b64decode(cleaned, validate=True)
    except (ValueError, binascii.Error):
        raise ValueError("Provider returned invalid base64 image data") from None
    if not raw or len(raw) > MAX_IMAGE_BYTES:
        raise ValueError("Decoded image is empty or exceeds 32 MiB limit")
    return raw


def _verify_and_normalize_png(raw: bytes) -> tuple[bytes, tuple[int, int]]:
    if Image is None:
        raise ValueError("Pillow is required to verify generated images. Run: python -m pip install -r requirements.txt")
    try:
        with Image.open(io.BytesIO(raw)) as opened:
            if getattr(opened, "n_frames", 1) != 1:
                raise ValueError("Provider returned an animated image; single still frame required")
            opened.verify()
        with Image.open(io.BytesIO(raw)) as opened:
            mode = "RGBA" if "A" in opened.getbands() else "RGB"
            normalized = opened.convert(mode)
            normalized.load()
            size = normalized.size
            out = io.BytesIO()
            normalized.save(out, format="PNG")
            return out.getvalue(), size
    except (OSError, ValueError) as error:
        if isinstance(error, ValueError) and "single still frame" in str(error):
            raise
        raise ValueError("Provider output is not a valid still image") from None


def _openai_size(width: int, height: int, size_override: str | None) -> str:
    if size_override:
        if not re.fullmatch(r"(?:auto|[1-9][0-9]{2,3}x[1-9][0-9]{2,3})", size_override):
            raise ValueError("Invalid OpenAI size string; expected WxH or auto")
        return size_override
    if width == height:
        return "1024x1024"
    return "1536x1024" if width > height else "1024x1536"


def _gemini_aspect_ratio(width: int, height: int) -> str:
    ratio = width / height
    candidates = {
        "1:1": 1.0,
        "2:3": 2 / 3,
        "3:2": 3 / 2,
        "3:4": 3 / 4,
        "4:3": 4 / 3,
        "9:16": 9 / 16,
        "16:9": 16 / 9,
    }
    return min(candidates, key=lambda key: abs(candidates[key] - ratio))


def _substitute_workflow(node: Any, replacements: dict[str, Any]) -> Any:
    if isinstance(node, dict):
        return {k: _substitute_workflow(v, replacements) for k, v in node.items()}
    if isinstance(node, list):
        return [_substitute_workflow(item, replacements) for item in node]
    if isinstance(node, str):
        if node in replacements:
            return replacements[node]
        result = node
        for token, value in replacements.items():
            if token in result:
                result = result.replace(token, str(value))
        return result
    return node


def generate_openai(
    prompt: str,
    *,
    width: int = 1024,
    height: int = 1536,
    model: str | None = None,
    base_url: str | None = None,
    size: str | None = None,
    quality: str | None = None,
    api_key_env: str = "OPENAI_API_KEY",
    require_api_key: bool = True,
    loopback_only: bool = False,
    timeout: float = 180.0,
    env_file: Path | None = None,
) -> tuple[bytes, dict[str, Any]]:
    """Call an OpenAI or OpenAI-compatible `/images/generations` endpoint."""
    _validate_dimensions(width, height)
    chosen_model = _validate_model(model or (DEFAULT_LOCAL_OPENAI_MODEL if loopback_only else DEFAULT_OPENAI_MODEL))
    endpoint_root = _validate_base_url(
        base_url or (DEFAULT_LOCAL_OPENAI_URL if loopback_only else DEFAULT_OPENAI_BASE_URL),
        loopback_only=loopback_only,
    )
    key = _resolve_secret(api_key_env, required=require_api_key, env_file=env_file)
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    payload: dict[str, Any] = {
        "model": chosen_model,
        "prompt": prompt,
        "n": 1,
        "size": _openai_size(width, height, size),
    }
    if not loopback_only:
        payload["output_format"] = "png"
    else:
        payload["response_format"] = "b64_json"
    if quality:
        payload["quality"] = quality

    url = endpoint_root if endpoint_root.endswith("/images/generations") else endpoint_root + "/images/generations"
    response = _http_json("POST", url, payload, headers=headers, timeout=timeout)
    items = response.get("data")
    if not isinstance(items, list) or not items or not isinstance(items[0], dict):
        raise ValueError("OpenAI-compatible response did not contain image data")
    item = items[0]
    if isinstance(item.get("b64_json"), str):
        raw = _decode_base64_image(item["b64_json"])
    elif isinstance(item.get("url"), str):
        download_url = item["url"].strip()
        parsed_dl = url_parse.urlsplit(download_url)
        if (
            parsed_dl.scheme not in ("http", "https")
            or not parsed_dl.hostname
            or parsed_dl.username
            or parsed_dl.password
        ):
            raise ValueError("Provider returned an invalid or credentialed image download URL")
        if loopback_only and not _is_loopback_host(parsed_dl.hostname):
            raise ValueError("Local provider returned a non-loopback image download URL")
        if not _is_loopback_host(parsed_dl.hostname) and parsed_dl.scheme != "https":
            raise ValueError("Provider returned an insecure image download URL")
        raw = _http_bytes(download_url, timeout=timeout)
    else:
        raise ValueError("OpenAI-compatible response missing b64_json or url")
    png_bytes, actual_size = _verify_and_normalize_png(raw)
    return png_bytes, {
        "model": chosen_model,
        "endpoint": endpoint_root,
        "requested_size": payload["size"],
        "actual_size": list(actual_size),
    }


def generate_gemini(
    prompt: str,
    *,
    width: int = 1024,
    height: int = 1536,
    model: str | None = None,
    base_url: str | None = None,
    timeout: float = 180.0,
    env_file: Path | None = None,
) -> tuple[bytes, dict[str, Any]]:
    """Call Google Gemini native image (`:generateContent`) or Imagen (`:predict`) API."""
    _validate_dimensions(width, height)
    chosen_model = _validate_model(model or DEFAULT_GEMINI_MODEL)
    endpoint_root = _validate_base_url(base_url or DEFAULT_GEMINI_BASE_URL, loopback_only=False)
    api_key = _resolve_secret("GEMINI_API_KEY", required=True, env_file=env_file)
    headers = {"x-goog-api-key": api_key}
    aspect_ratio = _gemini_aspect_ratio(width, height)

    if chosen_model.startswith("imagen-"):
        url = f"{endpoint_root}/models/{chosen_model}:predict"
        payload = {
            "instances": [{"prompt": prompt}],
            "parameters": {"sampleCount": 1, "aspectRatio": aspect_ratio, "outputOptions": {"mimeType": "image/png"}},
        }
        response = _http_json("POST", url, payload, headers=headers, timeout=timeout)
        predictions = response.get("predictions")
        if not isinstance(predictions, list) or not predictions or not isinstance(predictions[0], dict):
            raise ValueError("Imagen response did not contain predictions")
        encoded = predictions[0].get("bytesBase64Encoded")
        raw = _decode_base64_image(encoded)
    else:
        url = f"{endpoint_root}/models/{chosen_model}:generateContent"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseModalities": ["IMAGE"],
                "imageConfig": {"aspectRatio": aspect_ratio},
            },
        }
        response = _http_json("POST", url, payload, headers=headers, timeout=timeout)
        encoded = None
        for candidate in response.get("candidates", []):
            if not isinstance(candidate, dict):
                continue
            parts = candidate.get("content", {}).get("parts", [])
            for part in parts:
                if isinstance(part, dict):
                    inline = part.get("inlineData") or part.get("inline_data")
                    if isinstance(inline, dict) and isinstance(inline.get("data"), str):
                        encoded = inline["data"]
                        break
            if encoded:
                break
        if not encoded:
            raise ValueError("Gemini response did not contain inline image data")
        raw = _decode_base64_image(encoded)

    png_bytes, actual_size = _verify_and_normalize_png(raw)
    return png_bytes, {
        "model": chosen_model,
        "endpoint": endpoint_root,
        "aspect_ratio": aspect_ratio,
        "actual_size": list(actual_size),
    }


def generate_local_comfy(
    prompt: str,
    *,
    workflow_path: str | Path,
    width: int = 1024,
    height: int = 1536,
    negative_prompt: str = "",
    seed: int = 1,
    base_url: str | None = None,
    allow_remote_local: bool = False,
    timeout: float = 300.0,
    poll_interval: float = 1.0,
) -> tuple[bytes, dict[str, Any]]:
    """Submit a user-supplied ComfyUI API workflow template to a local ComfyUI server."""
    _validate_dimensions(width, height)
    _validate_timeout(timeout)
    if type(seed) is not int or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    endpoint_root = _validate_base_url(base_url or DEFAULT_COMFY_URL, loopback_only=not allow_remote_local)
    wf_file = Path(workflow_path).resolve()
    if wf_file.is_symlink() or not wf_file.is_file():
        raise ValueError("ComfyUI workflow template file is missing or linked")
    raw_workflow = json.loads(wf_file.read_text(encoding="utf-8-sig"))
    if not isinstance(raw_workflow, dict) or not raw_workflow:
        raise ValueError("ComfyUI workflow template must be a non-empty JSON object")

    workflow = _substitute_workflow(
        raw_workflow,
        {
            "{{PROMPT}}": prompt,
            "{{NEGATIVE_PROMPT}}": negative_prompt,
            "{{WIDTH}}": width,
            "{{HEIGHT}}": height,
            "{{SEED}}": seed,
        },
    )
    queued = _http_json("POST", endpoint_root + "/prompt", {"prompt": workflow}, timeout=min(timeout, 60.0))
    prompt_id = queued.get("prompt_id")
    if not isinstance(prompt_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", prompt_id):
        raise ValueError("ComfyUI did not return a valid prompt_id")

    deadline = time.monotonic() + timeout
    image_meta = None
    while time.monotonic() < deadline:
        history = _http_json("GET", f"{endpoint_root}/history/{prompt_id}", timeout=min(timeout, 30.0))
        entry = history.get(prompt_id)
        if isinstance(entry, dict):
            outputs = entry.get("outputs")
            if isinstance(outputs, dict):
                for node_output in outputs.values():
                    images = node_output.get("images") if isinstance(node_output, dict) else None
                    if isinstance(images, list) and images and isinstance(images[0], dict):
                        image_meta = images[0]
                        break
            if image_meta is not None:
                break
            status_block = entry.get("status", {})
            if isinstance(status_block, dict) and status_block.get("status_str") == "error":
                raise ValueError("ComfyUI reported workflow execution error")
        time.sleep(max(0.05, min(poll_interval, 5.0)))

    if image_meta is None:
        raise ValueError("Timed out waiting for local ComfyUI output image")
    filename = image_meta.get("filename")
    if not isinstance(filename, str) or not filename or "/" in filename or "\\" in filename or ".." in filename:
        raise ValueError("ComfyUI returned an unsafe output filename")
    subfolder = str(image_meta.get("subfolder", ""))
    if "\\" in subfolder or subfolder.startswith("/") or ".." in subfolder.split("/"):
        raise ValueError("ComfyUI returned an unsafe output subfolder")
    folder_type = str(image_meta.get("type", "output"))
    if folder_type not in {"output", "temp"}:
        raise ValueError("ComfyUI returned an unsupported output folder type")
    query = url_parse.urlencode(
        {
            "filename": filename,
            "subfolder": subfolder,
            "type": folder_type,
        }
    )
    raw = _http_bytes(f"{endpoint_root}/view?{query}", timeout=min(timeout, 60.0))
    png_bytes, actual_size = _verify_and_normalize_png(raw)
    return png_bytes, {
        "model": "local-comfy-workflow",
        "endpoint": endpoint_root,
        "workflow_sha256": hashlib.sha256(wf_file.read_bytes()).hexdigest(),
        "prompt_id": prompt_id,
        "seed": seed,
        "actual_size": list(actual_size),
    }


def generate_local_a1111(
    prompt: str,
    *,
    width: int = 1024,
    height: int = 1536,
    negative_prompt: str = "text, speech bubble, watermark, signature, logo",
    steps: int = 24,
    cfg_scale: float = 6.5,
    seed: int = -1,
    model: str | None = None,
    base_url: str | None = None,
    allow_remote_local: bool = False,
    timeout: float = 300.0,
) -> tuple[bytes, dict[str, Any]]:
    """Call a local Automatic1111 / Forge `/sdapi/v1/txt2img` endpoint."""
    _validate_dimensions(width, height)
    if type(steps) is not int or not 1 <= steps <= 150:
        raise ValueError("steps must be an integer between 1 and 150")
    if isinstance(cfg_scale, bool) or not isinstance(cfg_scale, (int, float)) or not 0 <= cfg_scale <= 30:
        raise ValueError("cfg_scale must be between 0 and 30")
    if type(seed) is not int or seed < -1:
        raise ValueError("seed must be an integer >= -1")

    endpoint_root = _validate_base_url(base_url or DEFAULT_A1111_URL, loopback_only=not allow_remote_local)
    payload: dict[str, Any] = {
        "prompt": prompt,
        "negative_prompt": negative_prompt,
        "width": width,
        "height": height,
        "steps": steps,
        "cfg_scale": float(cfg_scale),
        "seed": seed,
        "batch_size": 1,
        "n_iter": 1,
    }
    if model:
        payload["override_settings"] = {"sd_model_checkpoint": _validate_model(model)}

    response = _http_json("POST", endpoint_root + "/sdapi/v1/txt2img", payload, timeout=timeout)
    images = response.get("images")
    if not isinstance(images, list) or not images or not isinstance(images[0], str):
        raise ValueError("Local A1111/Forge response did not contain images[0]")
    raw = _decode_base64_image(images[0])
    png_bytes, actual_size = _verify_and_normalize_png(raw)
    return png_bytes, {
        "model": model or "local-a1111-active-checkpoint",
        "endpoint": endpoint_root,
        "steps": steps,
        "cfg_scale": float(cfg_scale),
        "seed": seed,
        "actual_size": list(actual_size),
    }


def generate_local_cmd(
    prompt: str,
    *,
    command: list[str],
    width: int = 1024,
    height: int = 1536,
    seed: int = 1,
    model: str | None = None,
    timeout: float = 600.0,
) -> tuple[bytes, dict[str, Any]]:
    """Run a local CLI model tool (`diffusers`, `sd-cli`, `mflux`) via argv list without shell=True."""
    _validate_dimensions(width, height)
    _validate_timeout(timeout)
    if not isinstance(command, list) or not command or any(not isinstance(arg, str) or not arg for arg in command):
        raise ValueError("local-cmd requires a non-empty argv list")
    if "{" in command[0] or "}" in command[0]:
        raise ValueError("local-cmd executable must not contain template placeholders")
    if not any("{output}" in arg for arg in command):
        raise ValueError("local-cmd template must include {output} placeholder")

    with tempfile.TemporaryDirectory(prefix="toon-local-cmd-") as tmp:
        stage = Path(tmp)
        prompt_file = stage / "prompt.txt"
        output_file = stage / "output.png"
        prompt_file.write_text(prompt, encoding="utf-8")
        replacements = {
            "{prompt_file}": str(prompt_file),
            "{output}": str(output_file),
            "{width}": str(width),
            "{height}": str(height),
            "{seed}": str(seed),
            "{model}": model or "",
        }
        argv = []
        for token in command:
            substituted = token
            for key, value in replacements.items():
                substituted = substituted.replace(key, value)
            argv.append(substituted)
        try:
            completed = subprocess.run(
                argv,
                check=False,
                capture_output=True,
                timeout=timeout,
                shell=False,
            )
        except (OSError, subprocess.SubprocessError) as error:
            raise ValueError(f"local-cmd failed to execute: {error.__class__.__name__}") from None
        if completed.returncode != 0:
            raise ValueError(f"local-cmd exited with code {completed.returncode}")
        if not output_file.is_file():
            raise ValueError("local-cmd completed without creating the expected {output} image file")
        raw = output_file.read_bytes()
    if not raw or len(raw) > MAX_IMAGE_BYTES:
        raise ValueError("local-cmd output image is empty or exceeds 32 MiB limit")
    png_bytes, actual_size = _verify_and_normalize_png(raw)
    return png_bytes, {
        "model": model or Path(command[0]).name,
        "executable": Path(command[0]).name,
        "seed": seed,
        "actual_size": list(actual_size),
    }


def provider_readiness(*, env_file: Path | None = None) -> dict[str, Any]:
    """Inspect local provider availability without network calls or leaking secret values."""
    def _env_state(var_name: str) -> str:
        try:
            value = _resolve_secret(var_name, required=False, env_file=env_file)
            return "configured" if value else "not_configured"
        except ValueError:
            return "invalid_or_placeholder"

    return {
        "default_provider": "imagegen",
        "supported_providers": list(SUPPORTED_PROVIDERS),
        "providers": {
            "imagegen": {
                "kind": "assistant_tool",
                "requires_external_opt_in": False,
                "status": "agent_managed",
                "note": "Use the AI agent's connected image tool, then import with --provider imagegen.",
            },
            "openai": {
                "kind": "external_api",
                "requires_external_opt_in": True,
                "credential_env": "OPENAI_API_KEY",
                "credential_status": _env_state("OPENAI_API_KEY"),
                "default_model": DEFAULT_OPENAI_MODEL,
                "default_base_url": DEFAULT_OPENAI_BASE_URL,
            },
            "gemini": {
                "kind": "external_api",
                "requires_external_opt_in": True,
                "credential_env": "GEMINI_API_KEY",
                "credential_status": _env_state("GEMINI_API_KEY"),
                "default_model": DEFAULT_GEMINI_MODEL,
                "default_base_url": DEFAULT_GEMINI_BASE_URL,
            },
            "local-openai": {
                "kind": "local_http",
                "requires_external_opt_in": False,
                "loopback_only_default": True,
                "optional_credential_env": "LOCAL_IMAGE_API_KEY",
                "credential_status": _env_state("LOCAL_IMAGE_API_KEY"),
                "default_base_url": os.environ.get("TOON_LOCAL_IMAGE_URL", DEFAULT_LOCAL_OPENAI_URL),
            },
            "local-comfy": {
                "kind": "local_http",
                "requires_external_opt_in": False,
                "loopback_only_default": True,
                "requires_workflow_template": True,
                "default_base_url": os.environ.get("TOON_COMFY_URL", DEFAULT_COMFY_URL),
            },
            "local-a1111": {
                "kind": "local_http",
                "requires_external_opt_in": False,
                "loopback_only_default": True,
                "default_base_url": os.environ.get("TOON_A1111_URL", DEFAULT_A1111_URL),
            },
            "local-cmd": {
                "kind": "local_subprocess",
                "requires_external_opt_in": False,
                "note": "Runs an operator-supplied argv template with {prompt_file} and {output} (no shell=True).",
            },
            "manual": {
                "kind": "manual_import",
                "requires_external_opt_in": False,
                "note": "Import hand-drawn or external-editor PNGs via `import --provider manual`.",
            },
        },
        "license_notice": (
            "Software MIT covers these adapters only. Check actual API terms (cloud providers) and "
            "model-weight/LoRA licenses (local models) before commercial use or publication."
        ),
    }


def generate_cut(
    job_dir: str | Path,
    cut_id: str,
    *,
    provider: str,
    allow_external_api: bool = False,
    allow_remote_local: bool = False,
    model: str | None = None,
    base_url: str | None = None,
    size: str | None = None,
    quality: str | None = None,
    workflow_path: str | Path | None = None,
    command: list[str] | None = None,
    negative_prompt: str = "",
    steps: int = 24,
    cfg_scale: float = 6.5,
    seed: int = 1,
    timeout: float = 180.0,
    auto_import: bool = False,
    replace: bool = False,
    env_file: Path | None = None,
) -> dict[str, Any]:
    """Generate one cut through an explicit backend while enforcing all factory workflow gates."""
    if provider not in EXECUTABLE_PROVIDERS:
        raise ValueError(
            f"Provider {provider!r} cannot be invoked directly by `generate`; "
            f"choose one of {', '.join(EXECUTABLE_PROVIDERS)}, or import externally created art with `import`."
        )
    if provider in EXTERNAL_API_PROVIDERS and not allow_external_api:
        raise ValueError(
            f"External API provider {provider!r} requires explicit --allow-external-api confirmation "
            "after verifying input permissions and provider terms."
        )

    from .factory import _load, _owned, _read, _save, import_cut
    from .operations import next_action

    root, job = _load(job_dir)
    action = next_action(root, cut_id)
    if action.get("action") != "generate":
        raise ValueError(
            f"Job gate blocked generation for {cut_id}: next action is {action.get('action')!r}. "
            "Resolve workflow/legal/replan/defect gates first."
        )
    if action.get("used_reference_ids"):
        raise ValueError(
            "Automated CLI providers currently run in text_only mode only; "
            "owned-reference jobs require explicit verified image attachment."
        )

    episode = _read(_owned(root, job["episode"]))
    cut = next(c for c in episode["cuts"] if c["id"] == cut_id)
    render_size = cut.get("render_size", [1024, 1536])
    width, height = _validate_dimensions(render_size[0], render_size[1])
    prompt = action["imagegen"]["prompt"]

    if provider == "openai":
        png_bytes, details = generate_openai(
            prompt,
            width=width,
            height=height,
            model=model,
            base_url=base_url,
            size=size,
            quality=quality,
            api_key_env="OPENAI_API_KEY",
            require_api_key=True,
            loopback_only=False,
            timeout=timeout,
            env_file=env_file,
        )
    elif provider == "gemini":
        png_bytes, details = generate_gemini(
            prompt,
            width=width,
            height=height,
            model=model,
            base_url=base_url,
            timeout=timeout,
            env_file=env_file,
        )
    elif provider == "local-openai":
        png_bytes, details = generate_openai(
            prompt,
            width=width,
            height=height,
            model=model,
            base_url=base_url or os.environ.get("TOON_LOCAL_IMAGE_URL") or DEFAULT_LOCAL_OPENAI_URL,
            size=size,
            quality=quality,
            api_key_env="LOCAL_IMAGE_API_KEY",
            require_api_key=False,
            loopback_only=not allow_remote_local,
            timeout=timeout,
            env_file=env_file,
        )
    elif provider == "local-comfy":
        if workflow_path is None:
            raise ValueError("local-comfy requires --workflow PATH pointing to your ComfyUI API workflow JSON")
        png_bytes, details = generate_local_comfy(
            prompt,
            workflow_path=workflow_path,
            width=width,
            height=height,
            negative_prompt=negative_prompt,
            seed=seed,
            base_url=base_url or os.environ.get("TOON_COMFY_URL") or DEFAULT_COMFY_URL,
            allow_remote_local=allow_remote_local,
            timeout=timeout,
        )
    elif provider == "local-a1111":
        png_bytes, details = generate_local_a1111(
            prompt,
            width=width,
            height=height,
            negative_prompt=negative_prompt or "text, speech bubble, watermark, signature, logo",
            steps=steps,
            cfg_scale=cfg_scale,
            seed=seed,
            model=model,
            base_url=base_url or os.environ.get("TOON_A1111_URL") or DEFAULT_A1111_URL,
            allow_remote_local=allow_remote_local,
            timeout=timeout,
        )
    else:
        if not command:
            raise ValueError("local-cmd requires --cmd-json or repeated --cmd-arg specifying the command template")
        png_bytes, details = generate_local_cmd(
            prompt,
            command=command,
            width=width,
            height=height,
            seed=seed,
            model=model,
            timeout=timeout,
        )

    out_dir = _owned(root, "generated")
    out_dir.mkdir(parents=True, exist_ok=True)
    attempt = 1
    while (out_dir / f"{cut_id}_gen{attempt:03d}.png").exists():
        attempt += 1
    stem = f"{cut_id}_gen{attempt:03d}"
    image_path = out_dir / f"{stem}.png"
    prompt_path = out_dir / f"{stem}.prompt.txt"
    receipt_path = out_dir / f"{stem}.receipt.json"

    with image_path.open("xb") as stream:
        stream.write(png_bytes)
    with prompt_path.open("x", encoding="utf-8") as stream:
        stream.write(prompt)

    receipt = {
        "schema_version": 1,
        "cut_id": cut_id,
        "provider": provider,
        "model": details.get("model"),
        "generation_input_mode": job["generation_input_mode"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "image": image_path.relative_to(root).as_posix(),
        "image_sha256": hashlib.sha256(png_bytes).hexdigest(),
        "prompt_file": prompt_path.relative_to(root).as_posix(),
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "details": details,
        "visual_review": "not_reviewed",
        "legal_clearance": "not_issued",
    }
    _save(receipt_path, receipt)

    imported = None
    if auto_import:
        imported = import_cut(
            root,
            cut_id,
            image_path,
            prompt_path,
            replace=replace,
            provider=provider,
            model=details.get("model"),
            used_reference_ids=[],
        )

    return {
        "status": "generated_and_imported" if auto_import else "generated",
        "cut_id": cut_id,
        "provider": provider,
        "model": details.get("model"),
        "image": str(image_path),
        "prompt_file": str(prompt_path),
        "receipt": str(receipt_path),
        "imported": imported,
        "visual_review": "not_reviewed",
    }
