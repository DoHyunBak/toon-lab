# 에이전트 이미지 도구로 웹툰 제작 시작

사용자가 이 저장소를 작업 폴더로 연 Gemini, GPT/Codex, Claude 등 이미지 도구가 연결된 에이전트에게 남길 요청 예시다.

```text
이 저장소의 AGENTS.md를 읽고, 네 이미지 생성 도구로 샘플 웹툰 한 컷을 만들어줘.
그림에는 글자를 넣지 말고 Python으로 한글 식자(B/C 실측)와 세로 PNG 조립을 해줘.
모바일 390px 화면으로 검수하고 완성 PNG와 실제 생성·검수 기록의 경로를 알려줘.
```

아이디어만으로 회차를 만들 때의 예시:

```text
이 저장소의 AGENTS.md와 toon-production 스킬을 읽고,
"비 오는 밤 골목에서 길고양이와 붕어빵을 나누는 이야기"를 4~5컷 세로 웹툰으로 만들어줘.
먼저 1컷으로 그림체와 여백을 확인한 뒤 나머지 컷을 순차 생성하고,
layout-plan과 build-layout으로 한글 식자·모바일 390px QA·수정 반복까지 해줘.
```

원고가 있으면 원고의 사건·대사·컷 순서를 보존한다. 단순 문서 열람·수정 요청을 생성 실행 지시로 해석하지 않는다.

## 에이전트가 실행할 순서

1. `AGENTS.md`, `README.md`, `docs/public/AGENT_IMAGE_WORKFLOW.md`, `docs/public/skills/toon-production/SKILL.md`를 읽는다.
   중단·실패·재개는 `docs/public/skills/toon-recover/SKILL.md`를 따른다. 스킬 설치와 새 채팅은 필수 조건이 아니다.
2. `python -m src doctor`, `python -m src providers`로 연결된 이미지 도구(또는 API/로컬/직접 작화)와
   Python·Pillow·Pretendard를 확인한다. 실제 생성이 불가능하면 제약을 알리고 원고 정리나 `demo`를 진행한다.
3. 기존 job이 있으면 `status`와 `next`, 입력·출력 해시와 검수 이력을 확인하고 유효한 완료 컷을 재사용한다.
4. `genres`(선택) → `init`(또는 `init --genre <slug>`) → `hash-file` → `prepare`(기본 `anti_ai_craft: true`
   작화 기준 자동 주입, [작화 가이드](ANTI_AI_ART_DIRECTION.md)) → `adopt-workflow` → `next`로
   권한 근거와 텍스트 전용 프롬프트를 준비한다.
5. **1컷 기준선**을 생성·검수해 의상·소품·조명·좌우 비대칭(`viewer-left`/`viewer-right`) 앵커를 잠근 뒤
   나머지 컷을 순차 생성·`import`한다. 손가락 개수·외곽 테두리(`source_crop`)·결함 컷은 `import --replace`로
   교체하고 이력을 보존한다. 6개 장르 스타터 예시는 [쇼케이스 목록](examples/README.md)에 있다.
6. `layout-plan --output` → 실제 원화 관찰 좌표·보호 영역·꼬리·의미 역할 기입 → `layout-plan --update` →
   `build-layout`으로 조립하고, `viewport_qa/viewport_*.png`(390px)와 `slice_*.png`를 검수·수정 반복한 뒤
   `review --report`와 `package`를 실행한다.
7. 출력 절대 경로, 수행한 검사와 남은 제약, 다음 단계를 보고한다.
   mock·환경 준비·실제 생성·시각 검수·사람 승인·권리 검토를 각각 구분한다.

## 완성본 PNG 적재 전 무손실 압축

신규 완성본의 최종 조립·실제 검수 후 전달/적재 전에 `python -m src compress`(또는 루트 `compress_png.py`)를 실행한다.
[무손실 압축 사용법과 다른 세션용 프롬프트](PNG_COMPRESSION.md)를 따른다.

```sh
python -m src compress "workspace/delivery/master.png" "workspace/delivery/compressed/001화 - 회차 제목.png"
```

원본·기존 출력은 보존한다. 압축 영수증의 스캔라인/비-IDAT 청크 동일성과 전후 SHA-256·크기를
확인하고, 원격 적재 시 실제 원본 바이트 readback을 출력 해시·크기와 대조한다. 완성본에는 PNG만,
압축 전 원본·JSON·증빙은 작품별 백업/기록 폴더에 둔다. 용량 감소가 없어 원본을 채택해도 정상이다.
압축 실패 시 적재를 중단한다. 로컬 압축은 작품 승인·원격 검증을 대신하지 않는다.

원고·생성 이미지·실제 프롬프트·개인 기록·키는 Git에 추가하지 않는다.
커밋·외부 전송·게시·유료 사용은 현재 사용자 지시가 허용한 범위를 따른다.
