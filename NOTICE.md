# Third-Party Notices

This file summarizes the copyright, license, and service boundaries for `toon_lab`.
For the full upstream MIT license text and adaptation map, see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). For software vs. asset scope,
see [docs/public/LICENSE_SCOPE.md](docs/public/LICENSE_SCOPE.md).

## Project Software

- **`toon_lab` source code and public documentation:** MIT License — see [LICENSE](LICENSE).
- **Security and issue reporting:** See [SECURITY.md](SECURITY.md).

## Adapted Upstream Code (Bundled as Derivative Source)

- **[ahmet360/manga-studio](https://github.com/ahmet360/manga-studio)** (MIT License, Copyright (c) 2026 ahmet360)
  - Pinned commit: `2ac3cf4e3d1aaec7dd39ff44498e4e8a186733c4`
  - Adapted files: `src/bubble_renderer.py`, `src/webtoon_stitcher.py`, and reference grammar in `src/script_formatter.py`.
  - Complete upstream license text and adaptation notes are preserved in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Separately Installed Dependencies (Not Bundled)

- **[Pillow](https://github.com/python-pillow/Pillow)** — MIT-CMU license, installed separately via `requirements.txt`.
- **`setuptools`** — MIT license, used only when installing locally via `pyproject.toml` (`pip install -e .`).

## Fonts (Not Bundled in Source Releases)

- **[Pretendard v1.3.9](https://github.com/orioncactus/pretendard)** — SIL Open Font License 1.1 (`Medium 500` default, `Bold 700` emphasis).
  - Font binaries are downloaded locally by `tools/setup_open_fonts.py` and SHA-256 verified with `OFL.txt`.
  - Redistributed delivery packages must retain `font_licenses.json` and `licenses/Pretendard-OFL.txt`. See [docs/public/FONTS.md](docs/public/FONTS.md).

## Showcase Images (Outside Software MIT License)

- **`docs/public/examples/webtoon-preview.png`** and **`docs/public/examples/genre-*.png`** (`slice-of-life`, `romance`, `action-fantasy`, `mystery-thriller`, `sf-cyberpunk`, `comedy`) — demonstration excerpts only; excluded from the repository software MIT license. Do not reuse or redistribute those PNG images as MIT-licensed artwork. See [docs/public/examples/README.md](docs/public/examples/README.md) and [docs/public/LICENSE_SCOPE.md](docs/public/LICENSE_SCOPE.md).

## External Services, Local Model Runtimes, and User Materials (Not Bundled)

- **Image generation providers** (`src/image_providers.py`): communicates only over standard HTTP or operator-supplied subprocess boundaries (`openai`, `gemini`, `local-openai`, `local-comfy`, `local-a1111`, `local-cmd`, `manual`, `imagegen`). No SDKs, accounts, credits, local inference runtimes (such as ComfyUI, Automatic1111/Forge, `diffusers`, or `stable-diffusion.cpp`), model weights, checkpoints, VAEs, ControlNet adapters, or LoRAs are bundled or linked. Check actual API terms and local runtime/model/LoRA/ControlNet licenses before use or publication. See [docs/public/IMAGE_PROVIDERS.md](docs/public/IMAGE_PROVIDERS.md).
- **Optional TypeSafe/Jev review integration** (`src/typesafe_jev.py`): external service; requires separate account and compliance review when opted into. See [docs/public/LEGAL_QA.md](docs/public/LEGAL_QA.md).
- **User manuscripts, generated images, and local logs** stay in the operator's local workspace (`workspace/local/`) and retain their respective rights and obligations.
