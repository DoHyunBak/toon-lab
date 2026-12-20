---
name: toon-recover
description: Resume interrupted toon_lab episodes or diagnose repeated generation, rate-limit, continuity, and layout failures using receipts, hashes, review state, and replan records without duplicate generation or stale approvals.
---

# 상태를 확인하고 중복 없이 재개

저장소 루트 기준 [세션 연속성](../../SESSION_CONTINUITY.md)과 증상에 맞는
[트러블슈팅](../../TROUBLESHOOTING.md)을 읽습니다. 기존 파일을 지우거나 완료 표시·결합 해시를
고쳐 우회하지 않습니다. 핵심 CLI는 `python -m src <command>`입니다.

## 이미지 생성이 중단되거나 503·속도 제한이 발생한 경우

1. `python -X utf8 -m src status <JOB>`와 `next <JOB>`로 이미 반입된 컷 해시와 빠진 컷을 먼저 확인합니다.
   이미 완료된 컷은 원본 해시와 이미지를 확인해 재사용하고 중복 생성하지 않습니다.
2. 호스팅 이미지 도구(Gemini, GPT 등)에서 다수 동시 호출로 `503` 용량 부족이나 제한 오류가 나면
   즉시 병렬 호출을 멈추고 **1컷씩 순차 생성**으로 전환합니다. 수신·완료 여부를 알 수 없는 요청은
   자동으로 동일 요청을 반복 전송하지 않고 확인 가능한 결과와 불확실성을 먼저 기록합니다.
3. 도구 출력이 `.jpg`이거나 아티팩트 폴더·비정확 비율 프리셋이어도 그대로 `import`에 넘기면 됩니다.
   EXIF 정규화, 무손실 PNG 변환, 원본 바이트 보존을 `import`가 처리합니다.

## 원화 교체·식자·배치의 반복 실패

- **연속성·텍스트 결함으로 원화를 바꾼 경우:** 기존 버전을 지우지 말고 새 프롬프트로 생성한 뒤
  `python -m src import <JOB> <CUT_ID> <NEW_IMAGE> --replace --provider <PROVIDER> --prompt-file <PROMPT_TXT> --no-visual-references`로
  반입합니다. 구도·밝은 영역이 바뀌므로 이전 좌표를 재사용하지 말고 새 원화를 관찰해 `layout.json`을 수정합니다.
- **레이아웃 갱신과 새 조립:** 원화 교체나 `layout.json` 수정 뒤에는 반드시
  `python -m src layout-plan <JOB> --update <LAYOUT_JSON>`으로 실측 치수와 보호 영역을 검증한 다음,
  **새 디렉터리**로 `python -m src build-layout <JOB> <LAYOUT_JSON> --output-dir <NEW_DIR>`를 실행합니다.
  기존 출력 디렉터리는 덮어쓰지 않고 보존합니다.
- **B/C 치수·문구 불일치:** 글자를 축소하거나 `review.json` 해시를 고치지 말고
  `python -m src measure-balloon`으로 실측 치수를 확인하거나 `\n` 줄바꿈만 조정합니다(어절·문장부호 변경 금지).
- **재계획 차단(`pending_replan` / `resolve_sequence_defect`):** 증상, 실제 관찰 근거, 확인한 원인과
  남은 가설, 변경 방법, 재검증 결과를 기록합니다. 상태 파일만 삭제하거나 같은 프롬프트 해시를 새것처럼 적지 않습니다.
- **과거 검수 재사용 금지:** 원화나 조립본이 바뀌면 새 `viewport_qa/viewport_*.png`와 `slice_*.png`를
  다시 관찰한 뒤 새 `review.json` 사본으로 `python -m src review <JOB> --report <FILE>`을 제출합니다.

## 컨텍스트 인계

실제 진행 기록은 무시되는 `workspace/local/`에 남깁니다. 목표, 확정된 캐릭터·화풍 불변 조건,
완료 컷/버전·조립본 해시, 열린 결함, 다음 한 단계를 짧게 정리합니다. 대화 원문이나 키를 Git에
복사하지 않습니다.
