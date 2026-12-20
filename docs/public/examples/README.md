# 6개 장르 멀티모델 쇼케이스 및 스타터 키트

모든 장르 쇼케이스 PNG는 자체 창작 오리지널 3컷 원고에 **AI 티 줄이는 수작업 작화 기준**(`anti_ai_craft: true`,
[작화 디렉팅 가이드](../ANTI_AI_ART_DIRECTION.md))을 적용해 텍스트 전용으로 생성한 뒤,
로컬 Python(`layout-plan` → `build-layout` → Pretendard 실측 한글 식자 → `390px` 모바일 시각 QA →
`src compress` 무손실 압축)으로 조립한 시연 발췌본입니다.

> **라이선스 범위 안내:** 이 폴더의 모든 PNG 발췌 이미지(`webtoon-preview.png`, `genre-*.png`)는
> 시연 전용이며 저장소의 소프트웨어 MIT 라이선스 대상이 아닙니다([LICENSE_SCOPE.md](../LICENSE_SCOPE.md),
> [NOTICE.md](../../../NOTICE.md)). 반면 `genres/*.json` 스타터 키트는 소프트웨어 MIT 라이선스로 제공됩니다.

## 1. 모델별 생성 분담과 쇼케이스 목록

| 슬러그 | 장르 · 작품명 | 실제 생성 도구 | 발췌 PNG (`560px` 무손실) | 스타터 JSON | 크기 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `slice-of-life` | 일상·힐링 · 《늦은 밤 동네 세탁방》 | Gemini / Nano Banana | [genre-slice-of-life.png](genre-slice-of-life.png) | [slice-of-life.json](genres/slice-of-life.json) | 1.66 MB |
| `romance` | 로맨스 · 《버스 정류장의 이어폰 한 쪽》 | Gemini / Nano Banana | [genre-romance.png](genre-romance.png) | [romance.json](genres/romance.json) | 1.43 MB |
| `sf-cyberpunk` | SF·사이버펑크 · 《궤도역 7번 플랫폼》 | Gemini / Nano Banana | [genre-sf-cyberpunk.png](genre-sf-cyberpunk.png) | [sf-cyberpunk.json](genres/sf-cyberpunk.json) | 1.39 MB |
| `action-fantasy` | 액션·판타지 · 《균열 위의 마지막 검》 | GPT / Codex imagegen | [genre-action-fantasy.png](genre-action-fantasy.png) | [action-fantasy.json](genres/action-fantasy.json) | 1.54 MB |
| `mystery-thriller` | 미스터리·스릴러 · 《403호의 멈춘 시계》 | GPT / Codex imagegen | [genre-mystery-thriller.png](genre-mystery-thriller.png) | [mystery-thriller.json](genres/mystery-thriller.json) | 1.62 MB |
| `comedy` | 개그·코미디 · 《다이어트는 내일부터》 | GPT / Codex imagegen | [genre-comedy.png](genre-comedy.png) | [comedy.json](genres/comedy.json) | 1.43 MB |

기존 4컷 대표 쇼케이스: [webtoon-preview.png](webtoon-preview.png) (《임자의 모험》 1화 발췌).

## 2. 내 작업 폴더에서 바로 시작하기

```sh
python -m src genres
python -m src init workspace/local/my-slice --genre slice-of-life
python -m src init workspace/local/my-action --genre action-fantasy
```

`init --genre <slug>`는 해당 장르의 고정 캐릭터 외형, `anti_ai_craft: true` 설정, 3컷 오리지널 예시 원고,
`evidence.md`/`workflow.json` 초안을 Git 무시 경로인 `workspace/local/`에 생성합니다.
연결된 Gemini, GPT/Codex, Claude+MCP, 클라우드 API, 로컬 모델 어느 경로로도 같은 스타터 키트를 실행할 수 있습니다.

## 3. 검수·무결성 기준

- **원화 검수:** 전 18컷(Gemini 9컷 + GPT/Codex 9컷) 텍스트 전용 생성, 글자·숫자·로고·간판·워터마크·플라스틱 광택·보케 난립 배제, 손가락 개수 및 좌우 비대칭 연속성 확인. 결함 컷(`romance` 2컷 6지, `sf-cyberpunk` 3컷 팔 스트라이프 반전, `action-fantasy` 3컷 4지/닫힌 입)은 프롬프트를 보완해 재생성했습니다.
- **테두리 정리:** `sf-cyberpunk` 2컷의 미세한 외곽 흰/검은 프레임은 원본 PNG 바이트를 건드리지 않고 `layout.json`의 `source_crop`으로 안쪽만 잘라 조립했습니다.
- **모바일 QA:** 6개 장르 모두 `390px` `viewport_qa` 및 `full_strip.png` 전수 검수 `ALL_PASS` 확인 후 `560px` 무손실 압축(`src compress`) 및 SHA-256 고정(`tools/public_release.py`).
- **법적/승인 상태 구분:** 이 쇼케이스는 에이전트 시각 검수를 마친 기술 시연 발췌본이며, 사람 편집 승인(`not_reviewed`)이나 법률 클리어런스(`not_issued`)를 의미하지 않습니다.
