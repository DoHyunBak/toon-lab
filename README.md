# toon_lab

[English](README.md) · [한국어](README.ko.md) · [日本語](README.ja.md)

Create vertical-scroll webtoons with any image-capable AI model and Python. An agent uses its connected image-generation tool—such as Gemini (Nano Banana), GPT/Codex image tools, Claude with MCP, an opt-in cloud API, or a local model—to create text-free panel artwork. Local Python code handles Korean lettering, B/C-measured speech balloons, semantic panel layout, mobile `390px` viewport previews, and vertical PNG assembly.

No local GPU is required. This repository does not run an image-generation model itself. The agent must be able to generate and inspect images, save files locally, and execute commands.

> **No illegal use:** Never use this repository's skills, code, or workflows for illegal activity or to infringe anyone's rights. Read the [usage guidelines and prohibited uses](#usage-guidelines-and-prohibited-uses) before use.

## Make your first webtoon

You need Git, Python 3.11 or later, and an AI agent with image generation, image viewing, local file access, and command execution.

### 1. Clone the repository

```sh
git clone https://github.com/DoHyunBak/toon-lab.git
cd toon-lab
```

### 2. Open the folder in your AI agent

Open the cloned `toon-lab` folder as the agent's workspace and ask:

```text
Read AGENTS.md in this folder and create one sample webtoon panel using your image tool.
Do not draw text in the artwork. Add Korean lettering afterward with Python.
Tell me the path to the finished PNG.
```

Paste your manuscript or provide its file path to use your own story. To start from an idea:

```text
Read AGENTS.md and toon-production skill, then turn this idea into a 4-panel vertical webtoon:
"A stray cat taking shelter under an umbrella on a rainy night."
Create panel 1 first to check the style and negative space, then generate the rest sequentially.
Add Korean lettering with layout-plan and build-layout, inspect 390px mobile viewports, and refine.
```

The agent prepares Python and Pretendard, generates text-free art, applies measured Korean speech balloons, runs mobile QA, and assembles the result. No additional API key is needed when using an image tool already connected to the agent. To register the two workflow skills locally in `.agents/skills/`, run `python -m src skills --install`.

### 3. Open the result

Work files and results are saved under `workspace/local/`. In the job folder reported by the agent, open:

- **`full_strip.png`** — the complete vertical strip.
- **`slice_001.png` and subsequent slices** — split vertical images.
- **`read.html`** — a self-contained browser review viewer with mobile (`390px`), medium (`600px`), and full (`800px`) width toggles plus slice guides, when a review package with a disclosure notice was created.

If no image-generation tool is available, use the offline demo below to try lettering and assembly. See the [agent image workflow](docs/public/AGENT_IMAGE_WORKFLOW.md) for detailed commands. The linked operating guides are primarily in Korean; README guidance is available in all three languages above.

## Production example

**Excerpt from Episode 1 of 《임자의 모험》 (Imja's Adventure) · toon_lab production team · AI-generated artwork with Korean lettering**

Four panels from the completed work show adjusted panel sizes, spacing, and balloons placed to preserve facial expressions.

The example was made from an original manuscript and storyboard. Panels and character designs from other webtoons were not copied or traced, and images from other works were not supplied to the generation model. Production uses materials with an appropriate basis for use and follows the tools' and fonts' terms. See the [production and copyright review workflow](docs/public/COPYRIGHT_SAFETY.md).

Simple line sketches were used to plan character positions and eyelines where needed. The displayed artwork was generated through multiple attempts using text-only descriptions of the scenes and compositions. Results were compared and selected; Korean lettering, balloons, panel sizes, and spacing were then refined.

<img src="docs/public/examples/webtoon-preview.png" alt="Four vertical webtoon panels showing a truck driver greeting a cat and a child speaking to the cat" width="420">

[View the full-size example PNG](docs/public/examples/webtoon-preview.png)

## 6-genre multi-model showcase (anti-AI hand-inked craft)

Six original 3-cut starters showcase **hand-inked G-pen/Maru-pen linework, matte flat 2-tone cel shading, natural eyes, and zero glossy AI clichés**, generated text-only across both **Gemini (Nano Banana)** and **GPT / Codex (`image_generation`)**, then lettered and verified at `390px` mobile width with local Python and Pretendard.

Read the [anti-AI art direction guide](docs/public/ANTI_AI_ART_DIRECTION.md) or browse [all showcase notes and provenance](docs/public/examples/README.md).

<table>
  <tr>
    <td align="center" width="33%">
      <strong>Slice of Life</strong><br><sub>Gemini / Nano Banana</sub><br>
      <a href="docs/public/examples/genre-slice-of-life.png"><img src="docs/public/examples/genre-slice-of-life.png" alt="Slice of life 3-cut webtoon excerpt set in a quiet late-night laundromat" width="260"></a><br>
      <a href="docs/public/examples/genre-slice-of-life.png">Full PNG</a> · <a href="docs/public/examples/genres/slice-of-life.json">Starter JSON</a><br>
      <code>--genre slice-of-life</code>
    </td>
    <td align="center" width="33%">
      <strong>Romance</strong><br><sub>Gemini / Nano Banana</sub><br>
      <a href="docs/public/examples/genre-romance.png"><img src="docs/public/examples/genre-romance.png" alt="Romance 3-cut webtoon excerpt sharing a wired earphone at a dusk bus stop" width="260"></a><br>
      <a href="docs/public/examples/genre-romance.png">Full PNG</a> · <a href="docs/public/examples/genres/romance.json">Starter JSON</a><br>
      <code>--genre romance</code>
    </td>
    <td align="center" width="33%">
      <strong>Sci-Fi / Cyberpunk</strong><br><sub>Gemini / Nano Banana</sub><br>
      <a href="docs/public/examples/genre-sf-cyberpunk.png"><img src="docs/public/examples/genre-sf-cyberpunk.png" alt="Minimalist sci-fi 3-cut webtoon excerpt on an orbital station overlooking Earth" width="260"></a><br>
      <a href="docs/public/examples/genre-sf-cyberpunk.png">Full PNG</a> · <a href="docs/public/examples/genres/sf-cyberpunk.json">Starter JSON</a><br>
      <code>--genre sf-cyberpunk</code>
    </td>
  </tr>
  <tr>
    <td align="center" width="33%">
      <strong>Action / Fantasy</strong><br><sub>GPT / Codex imagegen</sub><br>
      <a href="docs/public/examples/genre-action-fantasy.png"><img src="docs/public/examples/genre-action-fantasy.png" alt="Action fantasy 3-cut webtoon excerpt slicing a violet sky rift on a Seoul rooftop" width="260"></a><br>
      <a href="docs/public/examples/genre-action-fantasy.png">Full PNG</a> · <a href="docs/public/examples/genres/action-fantasy.json">Starter JSON</a><br>
      <code>--genre action-fantasy</code>
    </td>
    <td align="center" width="33%">
      <strong>Mystery / Thriller</strong><br><sub>GPT / Codex imagegen</sub><br>
      <a href="docs/public/examples/genre-mystery-thriller.png"><img src="docs/public/examples/genre-mystery-thriller.png" alt="Mystery thriller 3-cut webtoon excerpt with a dim corridor and cracked wristwatch" width="260"></a><br>
      <a href="docs/public/examples/genre-mystery-thriller.png">Full PNG</a> · <a href="docs/public/examples/genres/mystery-thriller.json">Starter JSON</a><br>
      <code>--genre mystery-thriller</code>
    </td>
    <td align="center" width="33%">
      <strong>Comedy</strong><br><sub>GPT / Codex imagegen</sub><br>
      <a href="docs/public/examples/genre-comedy.png"><img src="docs/public/examples/genre-comedy.png" alt="Comedy 3-cut webtoon excerpt contrasting a tiny salad bowl with fried chicken" width="260"></a><br>
      <a href="docs/public/examples/genre-comedy.png">Full PNG</a> · <a href="docs/public/examples/genres/comedy.json">Starter JSON</a><br>
      <code>--genre comedy</code>
    </td>
  </tr>
</table>

```sh
python -m src genres
python -m src init workspace/local/my-episode --genre action-fantasy
```

All showcase PNGs under `docs/public/examples/` are demonstration excerpts and are excluded from the software MIT license; the JSON starter kits are covered by MIT.

## Run the offline demo

From the cloned folder, on Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tools/setup_open_fonts.py
.\.venv\Scripts\python.exe -m src.demo
```

On macOS or Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tools/setup_open_fonts.py
.venv/bin/python -m src.demo
```

The font setup tool downloads official Pretendard files and the OFL notice and verifies their hashes. After the demo, open `workspace/06_output_webtoon/demo/full_strip.png`. The demo uses a sample manuscript and synthetic placeholder artwork.

For missing Python or font prerequisites, run `-m src doctor` (or `-m src.factory doctor`) with your virtual environment's Python. You can also run `python -m src --help` for the unified CLI (`init`, `hash-file`, `setup-fonts --check`, `providers`, `prepare`, `adopt-workflow`, `next`, `import`, `measure-balloon`, `layout-plan`, `build-layout`, `build`, `review`, `package`, `compress`, `skills`, `release`), or install the package locally with `pip install -e .` to use the `toon-lab` command. See [fonts](docs/public/FONTS.md) and [troubleshooting](docs/public/TROUBLESHOOTING.md).

## Production workflow

1. Turn the manuscript into scene briefs and confirm permissions for the inputs.
2. Generate text-free artwork with the agent's connected image tool and inspect it.
3. Import the artwork, then use Python and Pillow for Korean dialogue, balloons, sound effects, panel sizes, and spacing.
4. Assemble vertical PNGs and inspect flow and readability at mobile width.

See the [production runbook](docs/public/PRODUCTION_RUNBOOK.md) and [lettering and editing guide](docs/public/EDITORIAL_LETTERING_PLAYBOOK.md).

## Tools and source attribution

### Core tools

- **Image generation backends (all opt-in):** Use the agent's connected image tool (`imagegen`, default), cloud image APIs (`openai`, `gemini` with explicit `--allow-external-api`), local image servers or CLI runners (`local-openai`, `local-comfy`, `local-a1111`, `local-cmd` on loopback by default), or hand-drawn/external artwork (`manual`). Run `python -m src providers` to inspect local configuration. No API accounts, SDKs, or model weights are supplied; verify actual API terms and local model/LoRA licenses before use. See [image providers and licensing](docs/public/IMAGE_PROVIDERS.md).
- **Python and [Pillow](https://github.com/python-pillow/Pillow):** Process manuscript and panel files, render balloons and Korean lettering, and assemble vertical images. Dependencies are in [requirements.txt](requirements.txt). [Pillow licensing](https://pillow.readthedocs.io/en/stable/about.html#license).
- **[Pretendard](https://github.com/orioncactus/pretendard):** SIL OFL font for Korean lettering; Medium (500) by default and Bold (700) for emphasis. [Original license](https://github.com/orioncactus/pretendard/blob/v1.3.9/LICENSE) · [Font setup and policy](docs/public/FONTS.md).

Follow the [agent image workflow](docs/public/AGENT_IMAGE_WORKFLOW.md) for commands.

### Adapted and referenced code

**Original project: [ahmet360/manga-studio](https://github.com/ahmet360/manga-studio) · Copyright holder: ahmet360 · License: MIT**

**Pinned commit: [`2ac3cf4e3d1aaec7dd39ff44498e4e8a186733c4`](https://github.com/ahmet360/manga-studio/tree/2ac3cf4e3d1aaec7dd39ff44498e4e8a186733c4)**

| Local file | Original or reference source | Adaptation or reference scope |
| :--- | :--- | :--- |
| [src/bubble_renderer.py](src/bubble_renderer.py) | [manga-studio / bubbles.py](https://github.com/ahmet360/manga-studio/blob/2ac3cf4e3d1aaec7dd39ff44498e4e8a186733c4/bubbles.py) | Adapted balloon and tail geometry and measured wrapping for Korean lettering and collision checks. |
| [src/webtoon_stitcher.py](src/webtoon_stitcher.py) | [manga-studio / assemble_pages.py](https://github.com/ahmet360/manga-studio/blob/2ac3cf4e3d1aaec7dd39ff44498e4e8a186733c4/assemble_pages.py) | Adapted Pillow canvas, paste, and save operations for aspect-preserving vertical assembly and slicing. |
| [src/script_formatter.py](src/script_formatter.py) | [manga-studio](https://github.com/ahmet360/manga-studio/tree/2ac3cf4e3d1aaec7dd39ff44498e4e8a186733c4) | Independently written TXT/JSON adapter referencing the parser structure and grammar. |

**Full upstream copyright and MIT notices, with detailed adaptation notes, are preserved in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).** Attribution describes the code's origin; manga-studio does not need to be run separately.

### Optional review integration

The repository also contains **TypeSafe/Jev review integration code**. It is not required for basic image generation, lettering, or assembly. Configure it separately when choosing that review route. See the [review integration scope](docs/public/LEGAL_QA.md).

### Workflow research

Research into other production repositories and writing/editing materials is documented in the [authoring workflow](docs/public/AUTHORING_WORKFLOW.md) and [lettering and editing guide](docs/public/EDITORIAL_LETTERING_PLAYBOOK.md). These are references for planning and editorial decisions, not installation dependencies.

## Release scope

The public release contains production code, documentation, tests, generic JSON examples (including six genre starter kits), and the showcase excerpts above. The software's MIT license does not cover any showcase PNG image (`webtoon-preview.png` or `genre-*.png`). Manuscripts, other panel artwork, production records, model weights, font binaries, and credentials stay in the user's local workspace. Use the tool in an operator-controlled local environment; exposing local file-processing functions to the internet can allow outside access.

- [Source release procedure](docs/public/RELEASING.md)
- [Security policy and vulnerability reporting](SECURITY.md) (recommended: enable GitHub Secret Scanning and Push Protection)
- [MIT license](LICENSE), [notice summary](NOTICE.md), and [third-party notices](THIRD_PARTY_NOTICES.md)
- [License scope](docs/public/LICENSE_SCOPE.md)

## Usage guidelines and prohibited uses

**Use all skills, code, examples, and workflows in this repository only for lawful work within your legitimate authority. Do not use them to carry out illegal acts, assist another person's illegal acts, or provide instructions for carrying them out.** Calling an activity testing, research, or education does not make a prohibited use acceptable.

Prohibited uses include the following. Illegal acts and rights infringements remain prohibited even when not listed here.

- **Copyright or license infringement:** Copying, submitting, modifying, or distributing manuscripts, comics, images, fonts, models, or other materials without necessary permission or a lawful basis; removing required attribution or license notices.
- **Fraud, impersonation, or deception:** Impersonating a person or organization, fabricating evidence, production histories, or approval records to deceive people or cause financial harm.
- **Sexual exploitation and nonconsensual sexual imagery:** Creating, possessing, or distributing child sexual abuse material; creating or distributing sexual images, composites, or deepfakes without the subject's consent.
- **Privacy and personal-rights violations:** Collecting, disclosing, or externally transmitting personal information, private-life details, or confidential material without a lawful basis; use for stalking, threats, harassment, or defamation.
- **Unauthorized access or circumvention:** Accessing accounts, systems, or materials without authorization, stealing credentials, or improperly bypassing access controls, payment restrictions, or safeguards.
- **Other crimes or unlawful distribution:** Planning, encouraging, or supporting crimes, or selling, distributing, or spreading unlawful material.

Users must check and follow applicable laws, input rights and licenses, and the terms of connected AI services and publishing platforms. Verify the lawfulness of the actual inputs and generation, editing, and publication activities. An open repository, AI-generated output, or a passing automated check does not grant rights to someone else's material or guarantee a work's lawfulness.

**Agents must not execute requests that fall within these prohibited uses.** If input permissions or the permitted scope of external transmission are unclear, pause the affected work and verify the necessary basis. Never fabricate execution logs, review results, consent, or approvals to bypass restrictions.

These are project usage and operating guidelines. The software remains distributed under the existing [MIT license](LICENSE). Third-party materials and external services retain their respective rights and terms.

### Public skill developers consulted for these guidelines

The following sources informed the presentation of authorized scope, prohibited misuse, consent for external transmission, and user responsibility. The provisions above were written separately for webtoon and image production. These developers have not reviewed or endorsed this project.

- **Agent Skills Hub:** [Security Guardrails & Policy](https://github.com/agent-skills-hub/agent-skills-hub/blob/main/docs/SECURITY_GUARDRAILS.md) — authorized use, misuse prohibition, external-transmission consent, and user responsibility.
- **UnitOneAI / SecuritySkills:** [AI Data Privacy & Governance Review — Safety Notice](https://github.com/UnitOneAI/SecuritySkills/blob/main/skills/ai-security/ai-data-privacy/SKILL.md) — limiting work to authorized targets and prohibiting unauthorized use.

## Reporting problems and corrective action

This repository is reviewed for copyright, license, and security compliance, but oversights are still possible. If you discover any potential copyright infringement, license violation, missing attribution, security vulnerability, or other concern, we would greatly appreciate it if you let us know.

Please report general copyright, license, or attribution concerns through [this repository's GitHub Issues](https://github.com/DoHyunBak/toon-lab/issues) with the affected file or content, its original source, and the basis for the concern. For security vulnerabilities or reports containing nonpublic material, please follow the [security reporting guidance](SECURITY.md).

**If a problem is confirmed, I will immediately stop public access to and distribution of the affected content and take necessary action, including correcting attribution, modifying, or removing content. If the issue cannot be resolved or continued maintenance of the repository is inappropriate, I will immediately retire and delete the repository.**
