# AI 티 줄이는 웹툰 작화 디렉팅 가이드

`toon_lab`은 이미지 생성 프롬프트에 흔히 들어가는 `masterpiece`, `8k`, `photorealistic`,
`unreal engine` 같은 과장 키워드 대신, 한국 세로 스크롤 웹툰의 실제 수작업 펜선·채색·연출 어휘를
기본값(`anti_ai_craft: true`)으로 자동 주입합니다.

- 코드 구현: `src/genre_presets.py` (`ANTI_AI_CRAFT_BASELINE`, `BANNED_AI_BUZZWORDS`, `GENRE_PRESETS`)
- 자동 주입 지점: `src/factory.py` (`prepare` 실행 시 자동 포함, `"anti_ai_craft": false`로만 해제)
- 실제 생성 예시: [6개 장르 쇼케이스와 스타터 키트](examples/README.md)

## 1. AI 티를 빼는 10가지 핵심 원칙

1. **G펜·마루펜 강약선 명시:** 균일한 에어브러시 외곽선 대신 외곽은 선명하게, 머리카락·주름·원경은 가늘게 테이퍼지는 수작업 펜선을 요구합니다.
2. **매트 2톤 플랫 셀 채색:** 3D 인형 광택·플라스틱 피부·흐릿한 에어브러시 그라데이션을 금지하고, 딱딱한 경계의 매트 셀 그림자로 마감합니다.
3. **단순한 잉크 눈동자:** 보석·만화경처럼 과하게 반짝이는 AI 인형 눈을 배제하고, 단일 하이라이트 점 하나만 둔 담백한 눈매를 고정합니다.
4. **자연스러운 비대칭과 생활감:** 지나치게 대칭적인 포즈나 스튜디오 조명 대신, 힘을 뺀 시선·약간의 비대칭·장면 맥락에 맞는 일상 자세를 지시합니다.
5. **건축 원근의 선 위계:** 전경 인물과 배경 건축의 선 굵기·채도를 분리하고 원경은 단순 실루엣으로 정리해 정보 과밀을 막습니다.
6. **보케·스파클·렌즈플레어 금지:** 이유 없는 부유 입자, 빛망울(bokeh), 네온 안개, 과도한 볼륨 스모크를 명시적으로 차단합니다.
7. **가짜 간판·문짝 번호·로고 전면 배제:** 배달 상자·세탁기 패널·아파트 문·배경 간판·손목시계 문자판의 숫자·알파벳·로고·외계어를 금지합니다.
8. **글자·말풍선·외곽 테두리 금지:** 모든 대사·효과음·말풍선은 로컬 Python과 Pretendard(SIL OFL 1.1)로 후작업 식자합니다.
9. **시점 기준(viewer-left / viewer-right) 좌우 비대칭 잠금:** 한쪽 팔 완장/스트라이프, 주머니, 가르마, 접힌 귀처럼 좌우가 다른 디자인은 캐릭터의 좌/우뿐 아니라 **화면 기준(viewer-left / viewer-right)** 으로 명시해 반전을 막습니다.
10. **1컷 기준선(Benchmark) → 손가락·여백·연속성 검수:** 첫 컷에서 확인된 실제 디테일(리브 니트 결, 벨트 버클, 장갑 매듭, 배경 타일 색)을 후속 컷 프롬프트에 그대로 복사합니다.

## 2. 피해야 할 AI 버즈워드 표

`src/genre_presets.py`의 `BANNED_AI_BUZZWORDS`에 등록된 표현은 프리셋에서 사용하지 않습니다.

| 피할 표현 | 흔히 나타나는 부작용 | 대신 쓸 수작업 만화 어휘 |
| :--- | :--- | :--- |
| `masterpiece` | 과도한 장식·스파클·유화 질감 | `hand-inked Korean webtoon G-pen linework` |
| `8k` | 불필요한 노이즈·미세 텍스처 과밀 | `clean simplified architectural line hierarchy` |
| `photorealistic` | 플라스틱 피부·만화 식자와 이질감 | `matte flat 2-tone cel shading, crisp shadow shapes` |
| `unreal engine` | 3D 게임 갑옷 광택·체적 안개 | `high-contrast comic brush-pen contours, ink taper` |
| `hyperdetailed` | 녹아내린 잔디테일·외계어 간판 | `restrained flat color fills, simplified distant silhouettes` |
| `glossy airbrush` | 기름진 피부·뭉개진 그림자 | `matte paper-and-ink finish, hard-edge cel shadows` |
| `volumetric god rays` | 탁한 안개·뿌연 명암 | `tight directional light falloff, solid black shadow spotting` |
| `cinematic bokeh` | 산만한 빛망울 남발 | `calm uncluttered negative space for Korean lettering` |

## 3. 실전 제작에서 확인한 교훈

6개 장르 총 18컷(Gemini / Nano Banana 9컷 + GPT / Codex `image_generation` 9컷)을 텍스트 전용으로 직접 제작·검수하면서 확인한 체크리스트입니다.

- **좌우 반전 방지(`sf-cyberpunk` 3컷):** 뒷모습으로 방향을 돌리면 왼쪽 팔 주황 스트라이프와 왼쪽 허벅지 포켓이 오른쪽으로 뒤집히기 쉽습니다. `cut_003` 재생성 때 **화면 왼쪽(`viewer-left`) 팔에 주황 스트라이프와 포켓, 화면 오른쪽(`viewer-right`) 팔은 무지**라고 방향을 못 박아 해결했습니다.
- **손가락 개수 실물 검수(`romance` 2컷, `action-fantasy` 3컷):** 삽입 클로즈업이나 펼친 균형 손은 첫 시도에 6지 또는 4지로 나오기 쉽습니다. `EXACTLY 5 digits (1 thumb + 4 fingers)`를 명시하고, 생성 후 고해상도로 직접 세어 재생성합니다.
- **대사 연기 일치(`action-fantasy` 3컷):** 외침 대사(`"열려라—!"`)에는 반드시 `mouth wide open shouting`을 명시해 무표정한 입 다문 컷이 나오지 않게 합니다.
- **원본 무수정 외곽 테두리 제거(`sf-cyberpunk` 2컷):** 이미지 모델이 가끔 얇은 흰 여백+검은 프레임 테두리를 그립니다. 원본 PNG 바이트를 덮어쓰지 않고 `layout.json`의 `source_crop: [cx, cy, cw, ch]`(비율 1:1 유지)로 안쪽 그림만 깔끔하게 잘라냅니다.
- **오버행 말풍선과 배경색 이음매(`mystery-thriller` 3컷):** 말풍선이 컷 상단 바깥으로 살짝 솟는(`header_height > 0`) 연출에서는 `present_paper`를 페이지 여백과 같은 `#ffffff`로 맞추면 가로 띠 이음매가 사라집니다.
- **생각 풍선 점 대비:** 어두운 그림자나 밝은 타일 위 모두 잘 보이도록 불투명 흰색 채우기 + 짙은 먹 테두리 점 3개를 유지하고, 390px 축소 캡처에서 3점이 모두 읽히는지 확인합니다.

## 4. 이미지 모델별 운용 팁

| 경로 | 강점 | 주의할 점 |
| :--- | :--- | :--- |
| **Gemini (Nano Banana)** | 담백한 일상/로맨스/SF 톤, 빠른 순차 생성 | 다수 병렬 호출 시 HTTP `503` 제한 가능 → 1컷씩 순차 호출 권장. 가끔 흰/검은 외곽 테두리를 붙이므로 `source_crop`으로 정리. |
| **GPT / Codex (`image_generation`)** | 굵은 먹선·크로스해칭·개그 과장·역동적 액션 구도 | 파일 읽기 대신 프롬프트 인라인 전달, 비대화형 실행 시 표준입력 종료. 무지 상자·시계 문자판·입 열기 표정을 구체적으로 명시. |
| **Claude + MCP / 클라우드 API / 로컬 모델** | 각자의 연결 도구·로컬 LoRA/체크포인트 활용 | 외부 API는 `--allow-external-api` 명시 실행. 로컬 모델·LoRA·체크포인트의 상업/재배포 라이선스를 별도로 확인([이미지 백엔드 안내](IMAGE_PROVIDERS.md)). |

## 5. 6개 장르 작화 매트릭스

| 슬러그 | 장르 | 핵심 펜선·채색 | 여백·효과음 포인트 |
| :--- | :--- | :--- | :--- |
| `slice-of-life` | 일상·힐링 | 차분한 세피아·차콜 G펜, 오트밀/슬레이트 매트 셀 | 넉넉한 상단 타일/하늘 여백, 차분한 `#2b303a` 효과음 |
| `romance` | 로맨스 | 섬세한 마루펜, 살구·연남 노을 톤, 수작업 빗금 홍조 | 오버행 말풍선과 부드러운 엔딩 페이드, `#5b3a47` `"스윽"` |
| `action-fantasy` | 액션·판타지 | 강약 굵은 붓펜, 고대비 2톤, 날카로운 흰 잉크 검기 | 좁은 긴장 간격, `-11°` 굵은 `#f9f8fc`/`#181523` 타격음 |
| `mystery-thriller` | 미스터리·스릴러 | 굵은 먹 베타(`kurobeta`), 펜 크로스해칭, 차가운 회청색 | 긴 호흡 간격, `#ffffff` 배경 위 오버행 생각 풍선 3점 |
| `sf-cyberpunk` | SF·사이버펑크 | 제도펜 직선, 브러시드 티타늄/슬레이트, 극소 주황/시안 | 무지 콘솔 위 `#b8f4ff`/`#15202b` 기계음, 네온 난립 금지 |
| `comedy` | 개그·코미디 | 둥글고 경쾌한 굵은 G펜, 비비드 플랫 셀, 꾸불 향기선/집중선 | 과장 반전 구도, `#ff6a26` 기울어진 효과음, 선명한 펀치 엔딩 |

## 6. 새 작업에서 쓰기

```sh
python -m src genres
python -m src init workspace/local/my-episode --genre slice-of-life
```

개별 회차에서 자동 Anti-AI 프롬프트 블록을 끄고 싶을 때만 `episode.json`에 `"anti_ai_craft": false`를 넣습니다. 기본값(`true`)에서는 `prepare`가 모든 컷 프롬프트에 공통 규칙과 장르 스타일 블록을 자동 삽입합니다.
