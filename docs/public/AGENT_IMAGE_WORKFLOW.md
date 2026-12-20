# 이미지 생성 에이전트로 첫 웹툰 만들기

클론한 폴더에서 이미지 생성·보기·로컬 파일 저장·명령 실행이 가능한 AI 에이전트를 연다.
Gemini(Nano Banana 등), GPT/Codex `imagegen`, Claude+MCP, 클라우드 이미지 API(`openai`/`gemini`),
로컬 이미지 모델(`local-*`), 직접 작화(`manual`) 중 어느 경로든 사용할 수 있다.
“샘플 웹툰 한 컷 만들어줘” 또는 “이 아이디어로 4컷 세로 웹툰 만들어줘”라고 요청하면
아래 통합 CLI(`python -m src <command>`, `pip install -e .` 시 `toon-lab`) 순서로 실행한다.

## 1. 로컬 환경·백엔드 확인과 작업 초기화

- `python -m src doctor`로 Python 3.11+, Pillow, Pretendard 폰트, 로컬 쓰기를 확인하고
  `python -m src providers`로 사용 가능한 이미지 경로를 확인한다.
- 이미지 보기만 가능하거나 생성본을 로컬 파일로 받을 수 없다면 해당 제약을 먼저 알리고,
  원고 정리나 오프라인 데모(`python -m src demo`)까지 진행한다.
- 저장소 안 `.venv`를 쓰는 경우 활성화 없이 Windows `.venv/Scripts/python.exe`,
  macOS/Linux `.venv/bin/python`으로 실행한다. 한글 JSON 출력은 `-X utf8`을 권장한다.
- 새 작업마다 Git 무시 경로인 `workspace/local/<ep>`를 새로 사용한다. 기존 작업을 이어 달라면
  `status`와 `next`를 먼저 읽고 기존 출력을 덮어쓰지 않는다.
- 아이디어부터 창작할 때는 3~5컷 콘티와 캐릭터 고정 외형(헤어·의상·이너·신발·소품·동물 무늬/귀 모양)을
  정해 `init`으로 생성한다([작가 공정](AUTHORING_WORKFLOW.md) 참고). 실제 원고는 사건·순서·대사를 유지한다.

```sh
python -m src genres
python -m src init workspace/local/first-comic --genre slice-of-life
# 또는 직접 제목·컷 수·캐릭터 지정
python -m src init workspace/local/first-comic --title "비 오는 오후" --cuts 4 --character "mina=짧은 검정 단발, 초록 재킷"
```

`prepare`는 기본값(`anti_ai_craft: true`)으로 [AI 티 줄이는 수작업 작화 기준](ANTI_AI_ART_DIRECTION.md)과
장르 스타일 블록을 모든 컷 프롬프트에 자동 주입한다(해제가 필요할 때만 `episode.json`에 `"anti_ai_craft": false`).
실제 Gemini/GPT 생성 예시 6종과 스타터 JSON은 [6개 장르 쇼케이스](examples/README.md)에 있다.

샘플 1컷으로 먼저 시험할 때는 `workspace/local/first-comic/episode.json`에 다음 범용 예제를 넣을 수 있다.

```json
{
  "title": "비 오는 오후",
  "generation_input_mode": "text_only",
  "cuts": [
    {
      "id": "cut_001",
      "description": "비 오는 카페. 작은 테이블에 접힌 파란 우산과 흰 머그잔이 놓여 있다.",
      "prompt": "부드러운 색감과 또렷한 선. 글자·말풍선·테두리 없이 화면 윗부분을 차분히 비워 둔다.",
      "dialogue": [
        {"text": "비가 그칠 때까지.", "type": "narration", "position": "top"}
      ]
    }
  ]
}
```

```sh
python -m src prepare workspace/local/first-comic/episode.json --output-dir workspace/local/first-comic/job --characters workspace/local/first-comic/characters.json
```

등장인물 ID가 없는 원고에는 `--characters`를 생략한다. `prepare`는 프롬프트에 원시 대사 JSON 대신
자연어 여백 안내만 넣어 이미지 모델이 빈 말풍선이나 글자를 그릴 위험을 줄인다.

## 2. 권리 근거 연결, 1컷 기준선 생성 및 순차 반입

원고와 프롬프트의 이용 근거, 이미지 도구의 이용 조건, 전송 가능한 텍스트 범위를 확인해
`workspace/local/first-comic/evidence.md`에 적고, 소문자 SHA-256을 계산해 `workflow.json`을 작성한다.

```sh
python -m src hash-file workspace/local/first-comic/evidence.md
```

```json
{
  "version": "workflow-reviewed-v1",
  "legal_review_trigger": "workflow_changes_or_rights_reports",
  "reviewer": "<ACTUAL_REVIEWER>",
  "rights_basis": "<MANUSCRIPT_AND_INPUT_RIGHTS>",
  "license_conditions": "<ACTUAL_TOOL_AND_FONT_CONDITIONS>",
  "permitted_external_processing": "<ACTUAL_TOOL_AND_ALLOWED_TEXT_SCOPE>",
  "review_scope": "<EPISODE_AND_ALLOWED_ACTIONS>",
  "holds": [],
  "evidence": [{"path": "<ABSOLUTE_EVIDENCE_FILE>", "sha256": "<ACTUAL_SHA256>"}]
}
```

```sh
python -m src adopt-workflow workspace/local/first-comic/job --record workspace/local/first-comic/workflow.json
python -X utf8 -m src next workspace/local/first-comic/job
```

- `next`가 반환한 텍스트 전용 프롬프트를 연결된 이미지 도구(Gemini, GPT, Claude MCP 등)에 전달한다.
  클라우드 API나 로컬 서버/CLI를 쓸 때는 [이미지 백엔드 안내](IMAGE_PROVIDERS.md)의 `generate` 명령을 사용한다.
- **1컷 기준선(Benchmark) 먼저 검수:** 첫 컷에서 글자·말풍선·테두리가 생기지 않았는지, 손·소품·여백이
  깨끗한지 직접 본다. 통과한 컷에서 구체화된 의상·소품·조명 세부 특징을 나머지 컷 프롬프트에 고정 문구로
  반복하면 `text_only`에서도 연속성이 크게 올라간다. 좌우 비대칭 요소(한쪽 팔 스트라이프·주머니·가르마 등)는
  캐릭터 기준뿐 아니라 **화면 기준(`viewer-left` / `viewer-right`)** 으로 잠그고, 외곽 흰/검은 프레임이
  생기면 원본 바이트를 덮어쓰지 않고 `layout.json`의 `source_crop`으로 안쪽만 잘라낸다([작화 가이드](ANTI_AI_ART_DIRECTION.md)).
- **순차 생성 권장:** 호스팅 이미지 도구는 다수 병렬 호출 시 `503` 용량 오류가 나기 쉽다. 1컷씩(또는 소규모 배치)
  생성하고, 도구 출력이 `.jpg`나 고정 비율 프리셋(`1:1`, `3:4`, `2:3`)이어도 그대로 `import`하면 된다.
  실제 전달한 프롬프트와 도구·모델명(미공개 시 미공개로 기재)을 보존한다.

```sh
python -m src import workspace/local/first-comic/job cut_001 <GENERATED_IMAGE> --provider imagegen --model <MODEL_NAME> --prompt-file workspace/local/first-comic/cut_001.prompt.txt --no-visual-references
python -X utf8 -m src next workspace/local/first-comic/job
```

연속성·텍스트 결함이 있는 컷은 새 프롬프트로 다시 생성한 뒤 `import --replace`로 이전 버전을 보존하며 교체한다.

## 3. 편집 식자(B/C 실측), 의미 배치, 모바일 시각 QA 반복

빠른 임시 확인이 필요하면 `python -m src build workspace/local/first-comic/job`을 사용할 수 있다.
완성도 있는 세로 연출·B/C 실측 말풍선·모바일 `390px` 정지 화면 검증에는 아래 편집 경로를 사용한다.

```sh
python -m src layout-plan workspace/local/first-comic/job --output workspace/local/first-comic/layout.json
```

1. 모든 원화를 직접 관찰해 `layout.json`에 `role`·`link_after`, `protected_art_boxes`, `art_anchor`,
   `tail`, `edge_safe_box`(마지막 컷 하단 페이드 보호)와 필요 시 `header_height`/`footer_height`를 채운다.
   긴 대사는 글자 크기를 줄이지 말고 `\n`으로 자연스럽게 줄바꿈한다.
   - B/C 치수를 미리 계산할 때는 `python -m src measure-balloon "<텍스트>" --type normal --variant B --font-size 28 --canvas-width 800 --panel-height 1067`을 실행한다.
   - **생각 풍선(thought) 꼬리 주의:** 화면 밖 화자의 생각을 다른 인물·동물을 향해 아래로 찍지 말고,
     어두운 단색 배경 쪽으로 점을 배치해 `390px` 축소 화면에서도 3점이 읽히는지 확인한다.
   - `header_height`를 지정한 패널의 `tail` 좌표는 전체 패널 높이(`header + art + footer`) 기준이다.
2. 실측 갱신과 조립(수정할 때마다 새 `--output-dir` 사용):

```sh
python -m src layout-plan workspace/local/first-comic/job --update workspace/local/first-comic/layout.json
python -m src build-layout workspace/local/first-comic/job workspace/local/first-comic/layout.json --output-dir workspace/local/first-comic/layout_v1
```

3. `layout_v1/viewport_qa/viewport_*.png`(390px 모바일)와 `slice_*.png`(800px)를 직접 보고
   [식자·편집 기준](EDITORIAL_LETTERING_PLAYBOOK.md)에 따라 오탈자, 얼굴/머리카락/우산 테두리 간격,
   생각 풍선 점 가시성, 효과음 대비, 컷 간 여백 호흡을 검수한다. 문제가 있으면 최소 수정 후
   `--update` → 새 `layout_v2` 조립 → 재검수를 반복한다.
4. `job/review.json` 사본에 **결합 해시를 수정하지 않고** 실제 관찰한 7항목 근거만 작성해 제출한다.

```sh
python -m src review workspace/local/first-comic/job --report workspace/local/first-comic/review_observed.json
python -X utf8 -m src next workspace/local/first-comic/job
```

## 4. 검토 패키지, 무손실 압축, 전달

```sh
python -m src package workspace/local/first-comic/layout_v1/manifest.json --output-dir workspace/local/first-comic/review-v1
python -m src compress workspace/local/first-comic/review-v1/full_strip.png workspace/local/first-comic/compressed/001화.png
```

`review-v1/read.html`(390/600/800px 폭 전환·분할선 안내)과 `ai_notice_390.png`,
`review_images.zip`(`font_licenses.json`·`licenses/Pretendard-OFL.txt` 포함), 압축 영수증의 스캔라인
동일성을 확인한다. 최종 보고에서는 기술 `ready`, 에이전트 시각 검수, 사람의 작품 승인, 권리 클리어런스를
서로 구분하고 기본 전달은 로컬 파일로 유지한다.
