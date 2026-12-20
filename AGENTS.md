# toon_lab 에이전트 작업 지침

신규 대사·효과음·제목·고지는 검토된 오픈 라이선스 폰트만 사용한다. 기본은
Pretendard Medium(500), 명시적 강조는 Bold(700)이며 업계 통계가 아닌 제작 기준이다.
준비는 `python tools/setup_open_fonts.py`, 실제 파일·OFL 검사는 `src/font_policy.py`를
따른다. 시스템 폰트 fallback을 쓰지 않고, 전달 ZIP에 `font_licenses.json`과
`licenses/Pretendard-OFL.txt`를 포함한다. 기존 완성본·과거 기록은 변경하지 않는다.

이 저장소는 **특정 모델에 종속되지 않는다.** Gemini(Nano Banana 등), GPT/Codex 이미지 도구,
Claude+MCP, 외부 이미지 API(`openai`, `gemini`), 로컬 이미지 모델(`local-*`), 직접 작화(`manual`)
중 현재 환경에서 사용 가능한 경로를 사용한다. 현재 사용자가 지정한 작업 범위와 실제 실행 환경을 우선한다.

기본 프롬프트 준비(`prepare`)는 **AI 티를 줄이는 수작업 웹툰 작화 기준**(`anti_ai_craft: true` 기본값,
`src/genre_presets.py`)을 자동 주입한다. 6개 장르 스타터(`slice-of-life`, `romance`, `action-fantasy`,
`mystery-thriller`, `sf-cyberpunk`, `comedy`)는 `python -m src genres`로 확인하고
`python -m src init workspace/local/<ep> --genre <slug>`로 바로 시작할 수 있다.
상세 원칙과 실전 교훈은 [AI 티 줄이는 작화 가이드](docs/public/ANTI_AI_ART_DIRECTION.md)와
[6개 장르 쇼케이스](docs/public/examples/README.md)를 따른다.

## 웹툰 제작 요청

“웹툰 만들어줘”, “샘플 웹툰 한 컷”, “이 아이디어로 4컷 웹툰”, “이 원고를 웹툰으로”처럼
제작을 요청하면 [에이전트 이미지 제작 절차](docs/public/AGENT_IMAGE_WORKFLOW.md)와
`docs/public/skills/toon-production/SKILL.md`를 먼저 따른다.
`python -m src doctor`와 `python -m src providers`로 로컬 조립 환경과 이미지 도구 경로를 확인하고,
`genres`(선택) → `init`(또는 `init --genre <slug>`) → `hash-file` → `prepare` → `adopt-workflow` → `next` → `import` →
`layout-plan` / `measure-balloon` → `build-layout`(빠른 확인은 `build`) →
390px 모바일 시각 QA 반복 → `review` → `package` → `compress` 순서로 진행한다.
스킬 등록은 필수가 아니다. 일반 제작 요청에 별도 계정 또는 추가 API 키를 요구하지 않는다.

원고가 있으면 사건과 대사를 보존한다. 아이디어를 주며 창작을 요청하면 짧은 3~5컷(또는
요청 수) 콘티와 고정 캐릭터 외형표를 작성하고, 샘플을 요청하면 안내서의 범용 예제를 쓴다.
호스팅 이미지 도구는 병렬 `503` 제한을 피하기 위해 1컷 기준선 검수 후 순차 생성을 권장한다.

“착수해”, “시작해”는 대화의 현재 목표를 이어간다. 목표가 아직 없으면 웹툰 제작
환경을 확인한다. 한 컷 제작은 [착수 지시](docs/public/START_PROMPT.md)를 따른다.

스킬이 등록되지 않아도 `docs/public/skills/toon-production/SKILL.md`를 직접 읽어
실행할 수 있다. 기존 정상 환경과 같은 목표의 실제 실행 상태를 확인해 재사용·재개하고,
이미 유효하게 완료된 컷을 중복 생성하지 않는다. 완료 증거는 현재 프롬프트·출력·환경에
결합돼야 하며 모의 테스트 기록을 대신 쓰지 않는다.

이 규칙은 사용자의 실제 착수 요청에 적용한다. “착수 프롬프트 수정” 같은 문서 작업이나
인용문 속 단어를 설치·이미지 생성 명령으로 해석하지 않는다.

먼저 [시작 규칙](docs/public/AGENT_START.md), [인계 범위](docs/public/HANDOFF_COVERAGE.md),
[공정 결정](docs/public/WORKFLOW_DECISIONS.md)을 읽는다. 오류가 있으면
[트러블슈팅](docs/public/TROUBLESHOOTING.md)을 증상으로 찾는다.

## 작업에 맞는 스킬

- 아이디어·원고의 실제 회차 제작·식자·시각 QA·검수: `docs/public/skills/toon-production/SKILL.md`
- 중단·503 제한·실패·컨텍스트 인계에서 재개: `docs/public/skills/toon-recover/SKILL.md`

해당 파일을 직접 읽으면 설치 없이도 절차를 사용할 수 있다. 프로젝트 스킬로 등록하려면
`python -m src skills --check`로 먼저 확인한 뒤 `python -m src skills --install`을 실행한다.
설치기는 이 저장소의 제작·복구 두 스킬만 `.agents/skills/`에 복사하고 다른 기존 지침이나
사용자 전역 설정은 덮어쓰지 않는다. 새 스킬 검색을 지원하는 클라이언트에서는 새 대화/새로고침 뒤
`$toon-production`, `$toon-recover`를 사용한다.

## 지켜야 할 경계

1. 확인한 실수를 다음 실제 입력·코드·검사에 반영한다. 기록만 남기고 같은 실패를 반복하지 않는다.
2. 계획과 실제 실행을 구분한다. mock, 이미지 도구의 실제 생성, Python 조립, 시각 검수와 사람 승인을 각각 기록한다.
3. 원고 사건·ID·순서를 보존한다. 상세 AI 러프 반복 대신 간단한 선/텍스트 구도를 사용한다.
4. 이미지 생성은 에이전트에 연결된 도구(또는 명시적으로 승인된 API/로컬 백엔드)로 수행한다. 입력 모드와 실제 사용 도구·자료·프롬프트를 기록한다.
5. B/C 실측 글자 크기를 유지하고 장면 위 빈 공간(`art_anchor`)과 보호 영역(`protected_art_boxes`)을 직접 지정한다. 생각 풍선 점과 꼬리 끝 간격, 모바일 `390px` `viewport_qa` 결과를 실제로 본다.
6. 새 후보·수정은 이전 바이트·검수·거절 이력을 보존한다. receipt나 상태를 편집해 완료·승인으로 만들지 않는다.
7. Git에는 검토된 소스·운영 지식만 넣는다. 원고·실제 프롬프트·모델·폰트·이미지·개인 기록·secret은 제외한다.
8. 기본 전달 위치는 로컬이다. 원본과 작업 기록을 보존한다. 비공개 외부 적재는 사용자가 별도로 지정한 범위에서 수행하고 원본 바이트를 검증한다.

커밋·push·외부 전송·유료 사용은 현재 사용자 지시가 허용한 범위에서만 실행한다.
불필요하게 같은 승인을 반복해서 묻지 않는다. 필요한 실제 입력이나 권한이 없으면
해당 부분을 분리해 설명하고, 독립적으로 할 수 있는 작업을 계속한다.
