# SPDX-License-Identifier: MIT
"""Mocked multi-backend image provider and security boundary tests (no live network)."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from PIL import Image

from src import image_providers as ip
from src.factory import import_cut, prepare_job
from src.operations import next_action
from src.workflow_policy import VERSION as WORKFLOW_VERSION, adopt_workflow


def _png_bytes(color="#6c8fa3", size=(320, 480)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


def _b64_png(color="#6c8fa3", size=(320, 480)) -> str:
    return base64.b64encode(_png_bytes(color=color, size=size)).decode("ascii")


class _MockResponse:
    status = 200

    def __init__(self, data):
        self.body = data if isinstance(data, bytes) else json.dumps(data).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit=-1):
        return self.body if limit < 0 else self.body[:limit]


class ImageProviderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="provider-test-", dir=Path(__file__).resolve().parents[1])
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.env_file = self.root / ".env"
        self.job = self.root / "job"
        self.episode = self.root / "episode.json"
        self.episode.write_text(
            json.dumps(
                {
                    "title": "Synthetic provider fixture",
                    "generation_input_mode": "text_only",
                    "cuts": [
                        {
                            "id": "cut_001",
                            "description": "A quiet empty doorway",
                            "characters": [],
                            "dialogue": [],
                            "render_size": [512, 768],
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        prepare_job(self.episode, self.job)

    def _adopt_synthetic_workflow(self):
        evidence = self.root / "evidence.md"
        evidence.write_text("Synthetic provider test fixture only.", encoding="utf-8")
        record = self.root / "workflow.json"
        record.write_text(
            json.dumps(
                {
                    "version": WORKFLOW_VERSION,
                    "legal_review_trigger": "workflow_changes_or_rights_reports",
                    "reviewer": "Synthetic test",
                    "rights_basis": "Locally generated synthetic shapes",
                    "license_conditions": "No external artwork",
                    "permitted_external_processing": "Mocked test only",
                    "review_scope": "Provider unit test",
                    "holds": [],
                    "evidence": [
                        {"path": str(evidence), "sha256": hashlib.sha256(evidence.read_bytes()).hexdigest()}
                    ],
                }
            ),
            encoding="utf-8",
        )
        adopt_workflow(self.job, record)

    def test_provider_readiness_never_exposes_secret_values(self):
        canary = "synthetic-secret-value-never-print"
        self.env_file.write_text(f"OPENAI_API_KEY={canary}\nGEMINI_API_KEY=YOUR_GEMINI_API_KEY\n", encoding="utf-8")
        with patch.dict(os.environ, {"OPENAI_API_KEY": "", "GEMINI_API_KEY": "", "LOCAL_IMAGE_API_KEY": ""}):
            report = ip.provider_readiness(env_file=self.env_file)
        serialized = json.dumps(report)
        self.assertNotIn(canary, serialized)
        self.assertEqual(report["providers"]["openai"]["credential_status"], "configured")
        self.assertEqual(report["providers"]["gemini"]["credential_status"], "invalid_or_placeholder")
        self.assertEqual(report["providers"]["local-openai"]["credential_status"], "not_configured")

    def test_external_api_requires_explicit_opt_in_and_workflow_gate(self):
        with self.assertRaisesRegex(ValueError, "--allow-external-api"):
            ip.generate_cut(self.job, "cut_001", provider="openai", env_file=self.env_file)
        with self.assertRaisesRegex(ValueError, "Job gate blocked"):
            ip.generate_cut(
                self.job,
                "cut_001",
                provider="openai",
                allow_external_api=True,
                env_file=self.env_file,
            )

    def test_openai_adapter_contract_sanitizes_errors_and_auto_imports(self):
        self._adopt_synthetic_workflow()
        dummy_token = "test-openai-" + "fixture"
        self.env_file.write_text(f"OPENAI_API_KEY={dummy_token}\n", encoding="utf-8")
        with patch.object(ip.url_request, "build_opener") as builder:
            http = builder.return_value.open
            http.return_value = _MockResponse({"data": [{"b64_json": _b64_png(size=(512, 768))}]})
            result = ip.generate_cut(
                self.job,
                "cut_001",
                provider="openai",
                model="gpt-image-1",
                allow_external_api=True,
                auto_import=True,
                env_file=self.env_file,
            )
            sent = http.call_args.args[0]
            self.assertEqual(sent.full_url, "https://api.openai.com/v1/images/generations")
            self.assertEqual(sent.get_header("Authorization"), f"Bearer {dummy_token}")
        self.assertEqual(result["status"], "generated_and_imported")
        self.assertEqual(result["imported"]["provider"], "openai")
        self.assertEqual(result["imported"]["model"], "gpt-image-1")
        self.assertEqual(next_action(self.job)["action"], "build")
        receipt_text = Path(result["receipt"]).read_text(encoding="utf-8")
        self.assertNotIn(dummy_token, receipt_text)

        # HTTP errors must be sanitized and never echo the credential.
        with patch.object(ip.url_request, "build_opener") as builder:
            builder.return_value.open.side_effect = HTTPError(
                "https://api.openai.com", 401, f"bad key {dummy_token}", {}, io.BytesIO()
            )
            with self.assertRaises(ValueError) as caught:
                ip.generate_openai("test", env_file=self.env_file)
        self.assertNotIn(dummy_token, str(caught.exception))
        self.assertEqual(str(caught.exception), "Image provider returned HTTP 401")

    def test_gemini_and_imagen_adapters_send_key_in_header_not_url(self):
        dummy_token = "test-gemini-" + "fixture"
        self.env_file.write_text(f"GEMINI_API_KEY={dummy_token}\n", encoding="utf-8")
        with patch.object(ip.url_request, "build_opener") as builder:
            http = builder.return_value.open
            http.return_value = _MockResponse(
                {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "image/png", "data": _b64_png()}}]}}]}
            )
            png_bytes, details = ip.generate_gemini("doorway", model="gemini-2.5-flash-image", env_file=self.env_file)
            sent = http.call_args.args[0]
            self.assertIn(":generateContent", sent.full_url)
            self.assertNotIn(dummy_token, sent.full_url)
            self.assertEqual(sent.get_header("X-goog-api-key"), dummy_token)
            self.assertEqual(details["model"], "gemini-2.5-flash-image")
            self.assertTrue(png_bytes.startswith(b"\x89PNG"))

        with patch.object(ip.url_request, "build_opener") as builder:
            http = builder.return_value.open
            http.return_value = _MockResponse({"predictions": [{"bytesBase64Encoded": _b64_png()}]})
            png_bytes, details = ip.generate_gemini("doorway", model="imagen-3.0-generate-002", env_file=self.env_file)
            sent = http.call_args.args[0]
            self.assertIn(":predict", sent.full_url)
            self.assertEqual(details["model"], "imagen-3.0-generate-002")
            self.assertTrue(png_bytes.startswith(b"\x89PNG"))

    def test_local_http_providers_enforce_loopback_by_default(self):
        for fn in (
            lambda: ip.generate_openai("p", base_url="https://remote.example/v1", loopback_only=True, require_api_key=False),
            lambda: ip.generate_local_a1111("p", base_url="https://remote.example"),
            lambda: ip.generate_local_comfy("p", workflow_path=self.root / "wf.json", base_url="http://remote.example:8188"),
        ):
            with self.assertRaisesRegex(ValueError, "loopback"):
                fn()
        with self.assertRaisesRegex(ValueError, "https://"):
            ip.generate_local_a1111("p", base_url="http://remote.example:7860", allow_remote_local=True)
        cred_url = "https://" + "user" + ":" + "pass" + "@cdn.example/a.png"
        for bad_url in ("file:///etc/passwd", cred_url, "http://cdn.example/a.png"):
            with self.subTest(bad_url=bad_url), patch.object(ip.url_request, "build_opener") as builder:
                builder.return_value.open.return_value = _MockResponse({"data": [{"url": bad_url}]})
                with self.assertRaises(ValueError):
                    ip.generate_openai("p", base_url="http://127.0.0.1:8000/v1", require_api_key=False, loopback_only=True)

    def test_local_comfy_substitutes_template_and_fetches_verified_png(self):
        workflow = self.root / "comfy_workflow.json"
        workflow.write_text(
            json.dumps(
                {
                    "1": {"inputs": {"text": "{{PROMPT}}", "width": "{{WIDTH}}", "height": "{{HEIGHT}}", "seed": "{{SEED}}"}}
                }
            ),
            encoding="utf-8",
        )
        responses = [
            _MockResponse({"prompt_id": "abc-123"}),
            _MockResponse({"abc-123": {"outputs": {"9": {"images": [{"filename": "panel.png", "subfolder": "", "type": "output"}]}}}}),
            _MockResponse(_png_bytes(size=(512, 768))),
        ]
        with patch.object(ip.url_request, "build_opener") as builder:
            http = builder.return_value.open
            http.side_effect = responses
            png_bytes, details = ip.generate_local_comfy(
                "clean lineart scene",
                workflow_path=workflow,
                width=512,
                height=768,
                seed=42,
                poll_interval=0.05,
            )
            submitted = json.loads(http.call_args_list[0].args[0].data.decode("utf-8"))
            self.assertEqual(submitted["prompt"]["1"]["inputs"]["text"], "clean lineart scene")
            self.assertEqual(submitted["prompt"]["1"]["inputs"]["width"], 512)
            self.assertEqual(submitted["prompt"]["1"]["inputs"]["seed"], 42)
        self.assertTrue(png_bytes.startswith(b"\x89PNG"))
        self.assertEqual(details["prompt_id"], "abc-123")
        self.assertEqual(details["actual_size"], [512, 768])

    def test_local_a1111_decodes_and_verifies_image(self):
        with patch.object(ip.url_request, "build_opener") as builder:
            builder.return_value.open.return_value = _MockResponse({"images": [_b64_png(size=(512, 768))]})
            png_bytes, details = ip.generate_local_a1111("quiet doorway", width=512, height=768, steps=20)
        self.assertTrue(png_bytes.startswith(b"\x89PNG"))
        self.assertEqual(details["actual_size"], [512, 768])
        self.assertEqual(details["steps"], 20)

    def test_local_cmd_executes_without_shell_and_verifies_output(self):
        self._adopt_synthetic_workflow()
        runner = self.root / "local_runner.py"
        runner.write_text(
            "import sys\n"
            "from pathlib import Path\n"
            "from PIL import Image\n"
            "prompt = Path(sys.argv[1]).read_text(encoding='utf-8')\n"
            "assert prompt.strip()\n"
            "Image.new('RGB', (int(sys.argv[3]), int(sys.argv[4])), '#446688').save(sys.argv[2])\n",
            encoding="utf-8",
        )
        result = ip.generate_cut(
            self.job,
            "cut_001",
            provider="local-cmd",
            command=[sys.executable, str(runner), "{prompt_file}", "{output}", "{width}", "{height}"],
            model="local-diffusers-fixture",
            auto_import=True,
        )
        self.assertEqual(result["status"], "generated_and_imported")
        self.assertEqual(result["imported"]["provider"], "local-cmd")
        self.assertEqual(result["imported"]["model"], "local-diffusers-fixture")
        self.assertEqual(next_action(self.job)["action"], "build")

        with self.assertRaisesRegex(ValueError, "\\{output\\}"):
            ip.generate_local_cmd("prompt", command=[sys.executable, str(runner)])
        with self.assertRaisesRegex(ValueError, "placeholders"):
            ip.generate_local_cmd("prompt", command=["{model}", "{output}"])

    def test_local_comfy_rejects_unsafe_subfolder_and_folder_type(self):
        workflow = self.root / "comfy_bad.json"
        workflow.write_text(json.dumps({"1": {"inputs": {"text": "{{PROMPT}}"}}}), encoding="utf-8")
        for meta in (
            {"filename": "panel.png", "subfolder": "../secret", "type": "output"},
            {"filename": "panel.png", "subfolder": "", "type": "input"},
        ):
            with self.subTest(meta=meta), patch.object(ip.url_request, "build_opener") as builder:
                builder.return_value.open.side_effect = [
                    _MockResponse({"prompt_id": "abc-123"}),
                    _MockResponse({"abc-123": {"outputs": {"9": {"images": [meta]}}}}),
                ]
                with self.assertRaises(ValueError):
                    ip.generate_local_comfy("scene", workflow_path=workflow, poll_interval=0.05)

    def test_manual_provider_import_tracks_provenance_and_advances_workflow(self):
        self._adopt_synthetic_workflow()
        art = self.root / "hand_drawn.png"
        art.write_bytes(_png_bytes(size=(512, 768)))
        notes = self.root / "notes.txt"
        notes.write_text("Hand-drawn panel in Clip Studio Paint.", encoding="utf-8")
        imported = import_cut(
            self.job,
            "cut_001",
            art,
            notes,
            provider="manual",
            model="clip-studio-paint",
            used_reference_ids=[],
        )
        self.assertEqual(imported["provider"], "manual")
        self.assertEqual(imported["model"], "clip-studio-paint")
        self.assertEqual(next_action(self.job)["action"], "build")


if __name__ == "__main__":
    unittest.main()
