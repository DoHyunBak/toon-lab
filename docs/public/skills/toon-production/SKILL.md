---
name: toon-production
description: Turn an idea or manuscript into a reviewed Korean vertical webtoon using any connected image tool (Gemini, GPT, Claude MCP, API, local model, or manual art) and local Python editorial lettering, semantic layout, visual QA, and packaging.
---

# 아이디어·원고에서 검토 전달본까지

이 스킬은 특정 AI 모델에 종속되지 않습니다. Gemini(Nano Banana 등), GPT/Codex `imagegen`,
Claude+MCP, 클라우드 이미지 API(`openai`/`gemini`), 로컬 이미지 모델(`local-*`), 직접 작화(`manual`)
어느 경로로든 글자 없는 원화를 확보한 뒤, 로컬 Python으로 한글 식자·B/C 실측 말풍선·의미 배치·
세로 조립·모바일 시각 QA·고지 패키징을 수행합니다.

핵심 CLI는 `python -m src <command>`(가상환경 Python 권장, `pip install -e .` 시 `toon-lab`)입니다.
상세 운영은 [에이전트 이미지 제작 절차](../../AGENT_IMAGE_WORKFLOW.md),
[제작 운영](../../PRODUCTION_RUNBOOK.md), [식자·편집 기준](../../EDITORIAL_LETTERING_PLAYBOOK.md),
[AI 티 줄이는 작화 가이드](../../ANTI_AI_ART_DIRECTION.md), [6개 장르 쇼케이스](../../examples/README.md),
[이미지 백엔드 안내](../../IMAGE_PROVIDERS.md)를 따릅니다.

## Phase 0. 진입 분기와 환경·이미지 도구 판별

1. **요청 분류:** 단순 문서 열람·수정을 이미지 생성 지시로 해석하지 않습니다.
   - 아이디어만 있는 창작 요청 → Phase 1에서 짧은 3~5컷(또는 요청 수) 오리지널 콘티를 작성합니다.
   - 기존 원고가 있는 요청 → 사건·컷 ID·순서·대사를 보존합니다.
   - 샘플 시험 요청 → 범용 예제를 사용합니다.
2. **도구·환경 확인:** `python -m src doctor`와 `python -m src providers`로 Python, Pillow,
   Pretendard(`assets/fonts/pretendard/`), 설정된 백엔드를 확인합니다.
   - 내장 이미지 도구(`imagegen`)가 있으면 별도 API 키 없이 사용합니다.
   - 도구 출력이 `.jpg`이거나 고정 비율 프리셋(`1:1`, `3:4`, `2:3`)뿐이어도 정상입니다. `import`가
     EXIF 정규화와 무손실 PNG 변환, 원본 바이트 보존을 처리합니다.
   - 이미지 생성 도구가 전혀 없거나 로컬 저장이 불가능하면 제약을 먼저 알리고, 원고 정리나
     `python -m src demo` 오프라인 데모까지만 진행합니다.
3. **기존 작업 확인:** `workspace/local/` 아래 기존 job이 있으면 `status`와 `next`를 먼저 확인하고
   유효한 완료 컷을 중복 생성하지 않습니다. 모든 작품 자료·프롬프트·이미지는 `workspace/local/`에만 둡니다.

## Phase 1. 원고 설계·권리 근거·작업 준비

1. **아이디어 → 3~5컷 구조 설계** (신규 창작일 때, [작가 공정](../../AUTHORING_WORKFLOW.md) 참고):
   - 한 줄 목표와 컷당 전달 정보 하나를 정합니다.
   - 샷 크기·각도(원경 → 근접 반응 → 행동 → 감정 → 여운 원경 등)를 변주해 단조로운 나열을 피합니다.
   - 캐릭터별 **시각 불변 조건**(헤어 길이·가르마/귀 노출, 의상 색상·이너·신발·소품, 동물의 무늬·귀 모양·눈색)을
     `characters.json`에 구체적으로 적습니다. 좌우 비대칭 요소는 캐릭터 좌/우뿐 아니라 화면 기준(`viewer-left`/`viewer-right`)도 함께 명시합니다.
   - 각 컷 `prompt`에 **화풍·조명 공통 문구**, **글자·말풍선·테두리·보케·플라스틱 광택 금지**, **대사가 놓일 차분한 여백 위치**를
     자연어로 넣습니다(원본 원고 대사 JSON은 프롬프트에 그대로 붙이지 않습니다). `prepare`는 기본 `anti_ai_craft: true`로
     [AI 티 줄이는 작화 기준](../../ANTI_AI_ART_DIRECTION.md)과 장르 스타일을 자동 주입합니다(`"anti_ai_craft": false`로만 해제).
2. **작업 초기화와 권리 근거 연결:**
   ```sh
   python -m src genres
   python -m src init workspace/local/<ep> --genre <slice-of-life|romance|action-fantasy|mystery-thriller|sf-cyberpunk|comedy>
   # 또는 직접 제목·컷 수·캐릭터 지정
   python -m src init workspace/local/<ep> --title "<제목>" --cuts <N> --character "id=<고정 외형 설명>"
   python -m src hash-file workspace/local/<ep>/evidence.md
   python -m src prepare workspace/local/<ep>/episode.json --output-dir workspace/local/<ep>/job --characters workspace/local/<ep>/characters.json
   python -m src adopt-workflow workspace/local/<ep>/job --record workspace/local/<ep>/workflow.json
   python -X utf8 -m src next workspace/local/<ep>/job
   ```
   - `evidence.md`에는 실제 원고 출처, 이미지 도구 이용 조건, 허용 전송 범위, 폰트(Pretendard SIL OFL 1.1),
     미해결 보류 사항을 정직하게 기록합니다. `hash-file`의 소문자 SHA-256을 `workflow.json`에 넣고,
     미해결 조건이 없을 때만 `holds: []`로 채택합니다.
   - `generation_context.json`을 쓰는 경우 원고 ID·순서·전후 상태 충돌을 생성 전에 해소하고 `evidence`에 묶습니다.
   - 외부 API(`openai`, `gemini`)는 사용자가 명시적으로 허용한 경우에만 `--allow-external-api`로 실행합니다.

## Phase 2. 1컷 기준선(Benchmark) 생성 → 전 컷 순차 확장

1. **1컷 먼저 생성·관찰:** `cut_001` 하나만 생성해 `import`하고 고해상도로 직접 봅니다.
   - 확인: AI가 임의로 그린 글자·간판·말풍선·테두리·워터마크가 없는가? 손가락·소품·비례가 정상인가?
     상단·코너 대사 여백이 실제로 차분하게 비어 있는가?
2. **연속성 앵커 추출:** `cut_001`이 통과하면 실제 그려진 세부 요소(조임끈·안감·신발·우산 손잡이 색,
   선 굵기, 색온도 대비 등)를 고정 앵커 문구로 정리해 나머지 컷 프롬프트에 반복 포함합니다.
3. **순차(또는 소규모) 생성:** 호스팅 이미지 도구는 다수 동시 호출 시 `503` 용량 제한이 나기 쉽습니다.
   가능하면 1컷씩(또는 소규모 배치) 생성하고, 실제 전달한 정확한 프롬프트를 파일로 보존합니다.
   - `text_only` 모드에서는 이전 컷 이미지나 대화 이미지를 자동 첨부하지 않습니다.
   - 반입: `python -m src import <JOB> <CUT_ID> <IMAGE> --provider <imagegen|openai|gemini|local-*|manual> --model <MODEL_OR_OMITTED> --prompt-file <PROMPT_TXT> --no-visual-references`
4. **전 컷 원화 연속성 검수 & 교체:** 모든 원화를 나란히 비교해 좌우 반전(예: 접힌 귀 위치), 신발/이너 의상,
   소품 소유/상태, 손가락, 텍스트 유입을 점검합니다. 결함이 있으면 해당 컷만 새 프롬프트로 재생성해
   `import --replace`로 이력을 보존합니다. 공통 결함은 `sequence_defects.json`과 재계획 기록으로
   한 검증 컷을 먼저 확인한 뒤 확장합니다.
   - 재생성한 컷은 구도와 밝은 지점(가로등·처마 등)이 달라지므로 이전 좌표를 그대로 복사하지 않습니다.
   - 모델이 얇은 흰 여백+검은 패널 테두리를 그려 온 경우 원본 바이트는 덮어쓰지 않고 `layout.json`의
     `source_crop: [cx, cy, cw, ch]`(비율 유지)로 안쪽 그림만 깔끔하게 자릅니다.
   - 오버행 말풍선(`header_height > 0`)을 쓸 때는 `present_paper`를 페이지 여백과 같은 `#ffffff`로 맞추어 가로 띠 이음매를 없앱니다.

## Phase 3. 편집 식자(B/C 실측)와 의미 기반 배치

1. **초안 생성:** `python -m src layout-plan <JOB> --output workspace/local/<ep>/layout.json`
   - 기본 `build`는 빠른 임시 확인용입니다. 최종 품질본은 `layout-plan` → `build-layout`을 사용합니다.
   - 폰트는 검증된 Pretendard Medium(500) 기본, 명시적 강조(`weight: "bold"`) Bold(700)만 사용합니다.
     시스템 폰트 대체나 글자 자동 축소는 금지합니다([폰트 안내](../../FONTS.md)).
2. **원화 실제 관찰 좌표 기입:** 각 원화를 직접 보고 다음 값을 채웁니다.
   - `role`(`establish`, `wide`, `action`, `reaction`, `emotion`, `insert`, `impact`, `relationship`, `reveal`)
     및 `link_after`(`continuous`, `beat`, `scene_change`, `ending`).
   - `protected_art_boxes`: 얼굴·눈·손·핵심 소품·동물·간판이 없는 핵심 구도 영역(`[x, y, w, h]`).
   - `art_anchor`: 실제로 비어 있는 배경의 몸체 좌상단 좌표(`[x, y]`).
   - `tail`: 화자 방향을 정확히 가리키되 얼굴·머리카락·우산 테두리 선에 0px로 붙지 않게 여백을 남깁니다.
     **생각 풍선(thought) 꼬리 주의:** 화면 밖 화자의 생각이라면 절대로 다른 인물·동물을 향해 아래로 찍지 말고,
     밝은 줄무늬/처마 가장자리를 피해 어두운 단색 배경 쪽으로 점을 배치해 390px 축소에서도 3점이 읽히는지 확인합니다.
   - `header_height`를 준 컷에서는 `tail` 좌표가 `(header_height + art_y * art_h) / (header_height + art_h + footer_height)`
     기준임을 주의합니다.
   - 긴 대사는 글자를 줄이지 말고 자연스러운 의미 단위로 `\n` 줄바꿈합니다(`build-layout`이 어절 동일성을 검증합니다).
   - B/C 변형 치수 사전 확인은 `python -m src measure-balloon "<텍스트>" --type <...> --variant <B|C> --font-size <N> --canvas-width <W> --panel-height <H>`를 사용합니다.
   - 마지막 `reveal` 컷의 하단 페이드는 `edge_safe_box`로 인물·발끝을 보호하고, 필요 시 `header_height`·`footer_height`로
     모바일 첫/끝 호흡 여백을 둡니다(`ending_edge_ratio` 최대 `0.1`).
3. **실측 갱신·조립:**
   ```sh
   python -m src layout-plan <JOB> --update workspace/local/<ep>/layout.json
   python -m src build-layout <JOB> workspace/local/<ep>/layout.json --output-dir workspace/local/<ep>/layout_v1
   ```
   - `--update`가 보호 영역 충돌이나 빈 `protected_art_boxes` 경고를 보고하면 좌표를 고친 뒤 다시 실행합니다.
   - `build-layout`은 이전 결과를 보존하므로 매 수정마다 새 `--output-dir`(`layout_v2`, `layout_v3`...)을 지정합니다.

## Phase 4. 7항목 시각 QA와 최소 수정 반복 루프

`layout_v1/viewport_qa/viewport_*.png`(390px 모바일 정지 화면)와 `slice_*.png`(800px 세로 분할본)를
직접 보고 7항목(`composition`, `performance`, `continuity`, `pacing`, `lighting`, `lettering`, `story_fidelity`)을
검수합니다.

- 오탈자 0건, 말풍선 안쪽 여백(특히 마지막 짧은 줄), 우측/상단 390px 화면 여백, 꼬리 끝과 머리카락/우산 테두리의
  명확한 간격, 생각 풍선 점 3개 가시성, 효과음 색 대비/각도, 컷 간 여백 호흡과 엔딩 페이드 경계를 확인합니다.
- 결함은 가장 작은 계층부터 고칩니다: **줄바꿈·`tail`·`art_anchor` → `balloon_variant`·간격·`header/footer_height` → 원화 `import --replace`**.
- 수정 후 `layout-plan --update` → 새 `build-layout` → 변경 결과 전 컷 재관찰을 `needs_fix`가 0건이 될 때까지 반복합니다.
- **정직한 검수 기록:** `job/review.json`을 복사해 결합 해시는 절대 수정하지 말고, 실제 관찰 근거를 채운 뒤
  `python -m src review <JOB> --report <REPORT_JSON>`으로 제출합니다. 보지 않은 항목은 `not_reviewed`입니다.
- `python -X utf8 -m src next <JOB>`이 `"action": "ready"`를 반환하는지 확인합니다.

## Phase 5. 검토 패키지·무손실 압축·정직한 보고

```sh
python -m src package workspace/local/<ep>/layout_vN/manifest.json --output-dir workspace/local/<ep>/review-v1
python -m src compress workspace/local/<ep>/review-v1/full_strip.png workspace/local/<ep>/compressed/<파일명>.png
```

- `review-v1/ai_notice_390.png`를 직접 확인해 상단 AI 고지 가독성을 점검하고, `read.html`(390/600/800px 폭 전환·
  분할선 안내)과 `review_images.zip`(내 `font_licenses.json`·`licenses/Pretendard-OFL.txt` 포함)을 보존합니다.
- 압축 영수증의 스캔라인/비-IDAT 동일성과 전후 해시를 확인합니다.
- 최종 보고에서는 **환경 준비 / 오프라인 데모 / 실제 이미지 생성 / 조립 / 에이전트 시각 검수(`ready`) /
  사람의 작품 승인(`not_reviewed`) / 권리 클리어런스(`not_issued`)**를 반드시 분리해 적습니다.
- 반복 실패나 중단이 생기면 [트러블슈팅](../../TROUBLESHOOTING.md)과 [복구 스킬](../toon-recover/SKILL.md)을 따릅니다.
- 워터마크는 출처 식별 보조이며 복제 방지나 권리 인증이 아닙니다([라이선스 범위](../../LICENSE_SCOPE.md)).
  원고·이미지·프롬프트·개인 기록·키는 Git에 넣지 않고, 외부 전송·게시·유료 사용은 허용된 범위에서만 실행합니다.
