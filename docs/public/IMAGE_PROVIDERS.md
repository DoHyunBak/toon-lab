# 이미지 생성 백엔드 선택과 저작권·라이선스 안내

`toon_lab`은 특정 이미지 모델에 종속되지 않도록 **8가지 원화 경로**를 지원합니다.
모든 HTTP·CLI 어댑터는 Python 표준 라이브러리와 검증용 Pillow만 사용하며,
별도 SDK·계정·모델 가중치·체크포인트·LoRA를 저장소에 포함하지 않습니다.

현재 환경에서 어떤 경로가 준비되었는지는 네트워크 호출 없이 다음 명령으로 확인합니다.

```sh
python -m src providers
```

## 1. 지원하는 8가지 경로

| `--provider` | 분류 | 용도 / 예시 | 보안·실행 경계 |
| :--- | :--- | :--- | :--- |
| `imagegen` | 에이전트 내장 도구 (기본) | 에이전트에 연결된 GPT/Gemini/MCP 이미지 도구 | `next` 프롬프트를 도구에 전달 후 `import` |
| `openai` | 외부 클라우드 API | OpenAI Images API (`gpt-image-1`) 또는 OpenAI 호환 HTTPS API | `OPENAI_API_KEY` + `--allow-external-api` 필수, 리다이렉트 차단 |
| `gemini` | 외부 클라우드 API | Google Gemini 이미지 모델 / Imagen API | `GEMINI_API_KEY`(헤더 전송) + `--allow-external-api` 필수 |
| `local-openai` | 로컬 HTTP 서버 | `sd.cpp` server, LocalAI, `mlx-image`, FastAPI diffusers 래퍼 | 기본 루프백(`127.0.0.1`/`localhost`/`::1`)만 허용 |
| `local-comfy` | 로컬 HTTP 서버 | 로컬 ComfyUI (`/prompt`, `/history`, `/view`) | 기본 루프백 전용, 사용자 제공 `--workflow` JSON 필요 |
| `local-a1111` | 로컬 HTTP 서버 | 로컬 Automatic1111 / Forge / reForge (`/sdapi/v1/txt2img`) | 기본 루프백 전용 |
| `local-cmd` | 로컬 CLI / 스크립트 | `diffusers`, `sd-cli`, `mflux` 등 임의 로컬 실행 명령 | `shell=False` argv 리스트 실행, `{output}` 필수 |
| `manual` | 직접 작화 / 외부 앱 | Clip Studio Paint, Procreate, Krita, Photoshop 등 직접 제작 원화 | `import --provider manual`로 원본·이력 보존 반입 |

> 모든 `generate` 호출은 `next` 게이트(`workflow_review`, `legal_qa`, `sequence_defects`, `pending_replan`, `text_only` 입력 정책)를 그대로 통과해야 실행됩니다. 게이트를 우회해 생성할 수 없습니다.

## 2. 경로별 실행 예시

먼저 작업을 준비하고 허용 근거를 연결합니다.

```sh
python -m src init workspace/local/ep01 --title "첫 번째 화" --cuts 4
python -m src prepare workspace/local/ep01/episode.json --output-dir workspace/local/ep01/job
python -m src adopt-workflow workspace/local/ep01/job --record workspace/local/ep01/workflow.json
```

### A. 외부 이미지 모델 API (`openai`, `gemini`)

`.env.example`을 `.env`로 복사해 사용할 키만 로컬에 설정합니다(`.env`는 Git에 올리지 않습니다).
외부 전송은 반드시 `--allow-external-api`를 명시해야 실행됩니다.

```sh
# OpenAI Images API
python -m src generate workspace/local/ep01/job cut_001 --provider openai --model gpt-image-1 --allow-external-api --auto-import

# OpenAI 호환 원격 HTTPS API
python -m src generate workspace/local/ep01/job cut_001 --provider openai --base-url https://api.example.com/v1 --model custom-image-model --allow-external-api

# Google Gemini native image / Imagen API
python -m src generate workspace/local/ep01/job cut_001 --provider gemini --model gemini-2.5-flash-image --allow-external-api --auto-import
```

### B. 로컬 이미지 모델 (`local-openai`, `local-comfy`, `local-a1111`, `local-cmd`)

로컬 서버는 기본으로 루프백(`127.0.0.1`, `localhost`, `::1`)만 허용해 의도치 않은 외부 전송(SSRF)을 막습니다.
별도 LAN/사설 HTTPS 서버를 명시적으로 쓸 때만 `--allow-remote-local`과 `https://` 주소를 사용하세요.

```sh
# 1) 로컬 OpenAI 호환 서버 (기본 http://127.0.0.1:8000/v1)
python -m src generate workspace/local/ep01/job cut_001 --provider local-openai --model local-flux --auto-import

# 2) 로컬 ComfyUI (기본 http://127.0.0.1:8188, 사용자 워크플로 JSON에 {{PROMPT}}, {{WIDTH}}, {{HEIGHT}}, {{SEED}} 배치)
python -m src generate workspace/local/ep01/job cut_001 --provider local-comfy --workflow workspace/local/my_comfy_api.json --seed 42 --auto-import

# 3) 로컬 Automatic1111 / Forge (기본 http://127.0.0.1:7860)
python -m src generate workspace/local/ep01/job cut_001 --provider local-a1111 --steps 24 --cfg-scale 6.5 --auto-import

# 4) 로컬 CLI / diffusers 스크립트 (shell=False argv 전달)
python -m src generate workspace/local/ep01/job cut_001 --provider local-cmd \
  --cmd-arg python --cmd-arg workspace/local/my_diffusers.py \
  --cmd-arg --prompt-file --cmd-arg "{prompt_file}" \
  --cmd-arg --output --cmd-arg "{output}" \
  --cmd-arg --width --cmd-arg "{width}" --cmd-arg --height --cmd-arg "{height}" --auto-import
```

### C. 에이전트 도구 (`imagegen`) 및 직접 작화 (`manual`)

```sh
# 에이전트 도구로 생성한 PNG 반입
python -m src import workspace/local/ep01/job cut_001 workspace/local/ep01/cut_001.png \
  --provider imagegen --prompt-file workspace/local/ep01/cut_001.prompt.txt --no-visual-references

# 직접 그린 원화 또는 외부 드로잉 앱 출력 반입
python -m src import workspace/local/ep01/job cut_001 workspace/local/ep01/drawn_001.png \
  --provider manual --model clip-studio-paint --prompt-file workspace/local/ep01/cut_001.notes.txt --no-visual-references
```

설정 참고 양식은 [image_provider.example.json](templates/image_provider.example.json)을 확인하세요.

## 3. 저작권 및 라이선스 필수 점검표

`toon_lab` 소프트웨어의 [MIT 라이선스](../../LICENSE)는 **이 저장소의 코드와 문서**에만 적용됩니다.
아래 항목은 각각 별도의 권리와 이용 조건이 적용되므로 제작·상업 공개 전에 반드시 확인하세요.

1. **저장소 소프트웨어 및 제3자 코드 출처**
   - 프로젝트 소스: MIT License ([LICENSE](../../LICENSE))
   - 참고·수정 코드: `ahmet360/manga-studio` (MIT, 커밋 `2ac3cf4e3d1aaec7dd39ff44498e4e8a186733c4`, 전문은 [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) 보존)
   - 런타임 의존성: `Pillow` (MIT-CMU, [requirements.txt](../../requirements.txt)로 별도 설치)
   - 선택적 패키징 도구: `setuptools` (MIT, `pip install -e .` 시 사용, 번들하지 않음)
2. **글꼴 라이선스**
   - 신규 식자 기본 글꼴: 공식 `Pretendard v1.3.9` Medium(500) / Bold(700) — SIL Open Font License 1.1 ([FONTS.md](FONTS.md))
   - 폰트 바이너리는 소스 저장소에 포함하지 않으며, 전달본·ZIP에는 `font_licenses.json`과 `licenses/Pretendard-OFL.txt`를 함께 보존합니다.
3. **README 발췌 예시 이미지**
   - [webtoon-preview.png](examples/webtoon-preview.png)는 시연 전용이며 소프트웨어 MIT 라이선스 적용 대상이 아닙니다 ([LICENSE_SCOPE.md](LICENSE_SCOPE.md)).
4. **클라우드 이미지 API 이용 조건 (`openai`, `gemini`, 호환 API)**
   - 각 제공자의 현행 약관(상업적 이용 범위, 출력물 권리 귀속, 데이터 보관·재학습 거부 조건, 금지 콘텐츠 정책)을 사용 계정/플랜 기준으로 직접 확인합니다.
   - 비학습(no-training) 정책과 무보관(no-retention) 약정은 다릅니다.
5. **로컬 이미지 모델·체크포인트·LoRA·런타임 라이선스 (`local-*`)**
   - 로컬에서 실행한다고 해서 자동으로 상업 이용이나 배포가 허용되는 것은 아닙니다.
   - 체크포인트·VAE·텍스트 인코더·ControlNet·LoRA마다 라이선스가 다릅니다(예: Apache-2.0, CreativeML OpenRAIL++, 비상업 전용 Non-Commercial 라이선스, 매출 상한 커뮤니티 라이선스 등).
   - ComfyUI(GPL-3.0), Automatic1111/Forge(AGPL-3.0), `diffusers`(Apache-2.0), `stable-diffusion.cpp`(MIT) 등 로컬 런타임의 라이선스도 별도로 확인하고 준수하세요. `toon_lab`은 이들 코드를 포함하거나 링크하지 않고 표준 HTTP/서브프로세스 경계로만 통신합니다.
6. **사용자 원고·캐릭터·직접 작화 (`manual`) 및 타인 권리**
   - `toon_lab` 사용만으로 원고나 생성 결과물이 MIT로 전환되거나 저작권 무침해가 증명되지 않습니다.
   - 타인의 작품·캐릭터·화풍 무단 복제, 허가 없는 이미지 입력, 출처·고지 누락을 금지합니다. 자세한 통제와 한계는 [COPYRIGHT_SAFETY.md](COPYRIGHT_SAFETY.md)와 [LICENSE_SCOPE.md](LICENSE_SCOPE.md)를 따릅니다.
