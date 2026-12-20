# SPDX-License-Identifier: MIT
"""Anti-AI-look Korean webtoon craft baseline and six genre starter presets.

All presets use hand-inked lineart, matte 2-tone cel shading, natural eyes,
and clean comic ink visual language instead of glossy AI buzzwords. Starter
episodes stay text-only and strictly original.
"""
from __future__ import annotations

import copy

BANNED_AI_BUZZWORDS: tuple[str, ...] = (
    "masterpiece",
    "8k",
    "photorealistic",
    "unreal engine",
    "hyperdetailed",
    "glossy airbrush",
    "volumetric god rays",
    "cinematic bokeh",
)

ANTI_AI_CRAFT_BASELINE: str = "\n".join([
    "Anti-AI hand-drawn webtoon craft rules (mandatory):",
    "- Hand-inked Korean webtoon G-pen and Maru-pen linework with intentional line-weight variation (crisp darker outer contours, delicate hair/fabric lines, natural ink taper).",
    "- Flat 2-tone cel shading with crisp hard-edge shadow shapes and a matte paper-and-ink finish. NO glossy plastic skin, NO mushy airbrushed gradients, NO 3D-render doll glaze.",
    "- Natural, slightly asymmetric human proportions and candid mid-motion expressions with clean simple ink eyes (single crisp highlight dot; NO kaleidoscopic jeweled anime-doll irises).",
    "- Clean architectural perspective line hierarchy with flat color fills and simplified distant silhouettes. NO gibberish signboards, NO unreadable street posters, NO messy photo-bokeh spam, NO gratuitous floating sparkles or lens flares.",
    "- Strictly NO AI-drawn text, letters, numbers, speech bubbles, captions, sound effects, comic panel borders, watermarks, or signatures.",
])

_DEFAULT_WIDTH_RATIOS = {
    "card": 1,
    "establish": 1,
    "wide": 1,
    "action": 0.95,
    "reaction": 0.86,
    "emotion": 0.86,
    "insert": 0.74,
    "impact": 0.82,
    "relationship": 0.96,
    "reveal": 1,
}

_DEFAULT_GAPS = {
    "continuous": 0.035,
    "beat": 0.065,
    "scene_change": 0.18,
    "memory_enter": 0.18,
    "memory_exit": 0.18,
    "ending": 0.1,
}

GENRE_PRESETS: dict[str, dict[str, object]] = {
    "slice-of-life": {
        "slug": "slice-of-life",
        "name_ko": "일상·힐링",
        "name_en": "Slice of Life",
        "summary_ko": "담백한 펜선·매트 셀 채색·차분한 여백으로 늦은 밤 온기를 담는 3컷 스타터",
        "summary_en": "Warm matte cel shading, gentle pen lines, and unhurried breathing room.",
        "anti_ai_style_prompt": (
            "Korean everyday slice-of-life digital manhwa drawn with relaxed charcoal-brown G-pen ink lines, "
            "matte flat 2-tone cel shading, muted warm-oatmeal and slate-blue palette, candid unpolished silhouettes, "
            "hand-drawn laundry-shop and street perspective lines with zero plastic shine or bokeh spam."
        ),
        "layout_profile": {
            "canvas_width": 800,
            "width_ratios": {**_DEFAULT_WIDTH_RATIOS, "reaction": 0.88, "reveal": 1},
            "gap_viewport_ratios": {**_DEFAULT_GAPS, "continuous": 0.042, "beat": 0.068},
            "present_paper": "#ffffff",
            "ending_edge_ratio": 0.09,
        },
        "sfx_style": {
            "font_size": 36,
            "angle": -6,
            "ink": "#2b303a",
            "halo_ink": "#f7f5f0",
            "halo": 3.0,
        },
        "characters": {
            "seoyeon": {
                "description": (
                    "mid-20s Korean woman with messy low dark-brown ponytail (loose wisps near left cheek), "
                    "natural rounded ink eyes, matte oversized oatmeal-cream knit cardigan over plain charcoal crew-neck tee, "
                    "loose dark slate-grey slacks, worn white canvas sneakers, carrying a plain cream canvas tote bag"
                ),
                "reference_images": [],
            }
        },
        "episode": {
            "title": "늦은 밤 동네 세탁방",
            "genre": "slice-of-life",
            "anti_ai_craft": True,
            "generation_input_mode": "text_only",
            "cuts": [
                {
                    "id": "cut_001",
                    "description": "조용한 늦은 밤 동네 코인 세탁방 안. 서연이 회전하는 건조기 앞 플라스틱 의자에 앉아 조용히 기다린다. 화면 상단은 차분한 민트-화이트 타일 벽과 형광등 아래 여백으로 비워 둔다.",
                    "prompt": (
                        "Inside a quiet late-night neighborhood Korean coin laundromat with clean flat tiled walls, "
                        "blank unlabeled front-loading dryers (no text, no stickers, no numbers), and simple matte plastic chairs. "
                        "Seoyeon sits resting her chin slightly near the dryers, calm candid posture, flat warm overhead lighting "
                        "against cool blue glass window night reflections. Keep the top 30 percent calm flat tiled wall for lettering."
                    ),
                    "render_size": [1024, 1280],
                    "camera": {"shot": "MLS", "angle": "eye-level", "lens": "35mm", "position": "three-quarter"},
                    "characters": ["seoyeon"],
                    "dialogue": [
                        {"speaker": "", "text": "자정 무렵, 텅 빈 세탁방.", "type": "narration", "position": "top-left"},
                        {"speaker": "seoyeon", "text": "오늘 하루도\n어떻게든 끝났네.", "type": "normal", "position": "top-right"},
                    ],
                },
                {
                    "id": "cut_002",
                    "description": "막 꺼낸 따뜻한 흰 수건을 양 볼에 살짝 대고 지친 듯 안도하며 눈을 감고 미소 짓는 서연의 근접 컷. 오른쪽 상단은 밋밋한 세탁기 상단 벽면으로 차분히 비워 둔다.",
                    "prompt": (
                        "Warm intimate medium close-up of Seoyeon gently pressing a freshly dried folded plain white cotton towel "
                        "against both cheeks, eyes closed in a soft relieved tired smile, matte flat cel shadows under chin and cardigan folds. "
                        "Keep the upper-right corner plain matte pale-grey wall for a thought balloon."
                    ),
                    "render_size": [1024, 1024],
                    "camera": {"shot": "MCU", "angle": "eye-level", "lens": "50mm", "position": "three-quarter"},
                    "characters": ["seoyeon"],
                    "dialogue": [
                        {"speaker": "seoyeon", "text": "음... 이 냄새가\n제일 좋다.", "type": "thought", "position": "top-right"},
                    ],
                },
                {
                    "id": "cut_003",
                    "description": "새벽빛 푸른 조용한 골목길을 서연이 수건을 담은 크림색 에코백을 안고 집으로 걸어가는 뒷모습 원경 컷. 상단은 차분한 새벽 하늘 여백, 하단은 평탄한 골목 길로 열어 둔다.",
                    "prompt": (
                        "Quiet dawn-blue Korean residential alley drawn with clean simplified architectural ink lines and matte slate fills, "
                        "zero shop signs or text. Seoyeon walks calmly away holding her full cream canvas tote bag against her chest, "
                        "warm pale porch light tinting one side of her cardigan. Leave the top 35 percent open cool blue sky and the bottom "
                        "pavement uncluttered for a gentle fade-out."
                    ),
                    "render_size": [1024, 1280],
                    "camera": {"shot": "LS", "angle": "slight high angle", "lens": "35mm", "position": "three-quarter back"},
                    "characters": ["seoyeon"],
                    "dialogue": [
                        {"speaker": "", "text": "내일도, 따뜻하게 시작하면 돼.", "type": "narration", "position": "top"},
                    ],
                },
            ],
        },
    },
    "romance": {
        "slug": "romance",
        "name_ko": "로맨스",
        "name_en": "Romance",
        "summary_ko": "깨끗한 먹선·절제된 노을 팔레트·수작업 만화식 빗금 홍조로 설렘을 그리는 3컷 스타터",
        "summary_en": "Crisp ink contours, soft dusk flat tones, and hand-hatched comic blush lines.",
        "anti_ai_style_prompt": (
            "Modern Korean romance manhwa inked with fine expressive dark-sepia Maru-pen lines, crisp matte 2-tone cel shading, "
            "gentle late-afternoon apricot and dusty-indigo palette, delicate natural hair strands, simple honest eyes with a single ink catchlight, "
            "hand-drawn diagonal blush hatch marks when flustered. NO glossy lips, NO dreamy airbrush fog, NO floating glitter particles."
        ),
        "layout_profile": {
            "canvas_width": 800,
            "width_ratios": {**_DEFAULT_WIDTH_RATIOS, "insert": 0.78, "emotion": 0.90},
            "gap_viewport_ratios": {**_DEFAULT_GAPS, "continuous": 0.04, "beat": 0.072},
            "present_paper": "#fffdfa",
            "ending_edge_ratio": 0.08,
        },
        "sfx_style": {
            "font_size": 36,
            "angle": -5,
            "ink": "#5b3a47",
            "halo_ink": "#fffaf5",
            "halo": 3.0,
        },
        "characters": {
            "yujin": {
                "description": (
                    "early-20s Korean female university student with straight black shoulder-length hair tucked neatly behind left ear, "
                    "simple dark ink eyes, matte navy knit sweater vest over crisp white collared shirt, beige knee-length pleated skirt, "
                    "dark brown loafers, plain tan shoulder bag"
                ),
                "reference_images": [],
            },
            "doheon": {
                "description": (
                    "early-20s Korean male university student with neat short dark-brown hair parted naturally, "
                    "gentle brow and simple calm ink eyes, matte charcoal zip-up jacket worn open over plain light-grey crew-neck tee, "
                    "dark straight trousers, plain dark canvas sneakers"
                ),
                "reference_images": [],
            },
        },
        "episode": {
            "title": "버스 정류장의 이어폰 한 쪽",
            "genre": "romance",
            "anti_ai_craft": True,
            "generation_input_mode": "text_only",
            "cuts": [
                {
                    "id": "cut_001",
                    "description": "해 질 녘 대학가 간이 버스 정류장 벤치. 유진과 도헌이 적당한 거리를 두고 나란히 앉아 버스를 기다린다. 상단은 맑고 차분한 살구빛-연남색 늦은 오후 하늘로 비워 둔다.",
                    "prompt": (
                        "Late-afternoon Korean campus bus stop wooden bench under a clean steel-and-glass shelter (zero ads, zero route text, zero numbers). "
                        "Yujin sits on the left looking straight ahead; Doheon sits on the right slightly angled toward her with polite calm posture, "
                        "clean separation gap between them. Crisp architectural perspective lines and matte apricot-dusk flat shadows. "
                        "Keep the top 30 percent open calm dusk sky for lettering."
                    ),
                    "render_size": [1024, 1280],
                    "camera": {"shot": "MLS", "angle": "eye-level", "lens": "35mm", "position": "front"},
                    "characters": ["yujin", "doheon"],
                    "dialogue": [
                        {"speaker": "", "text": "오후 여섯 시, 막차 전 정류장.", "type": "narration", "position": "top-left"},
                        {"speaker": "doheon", "text": "심심하지 않아?", "type": "normal", "position": "top-right"},
                    ],
                },
                {
                    "id": "cut_002",
                    "description": "나무 벤치 위, 도헌의 손이 흰색 유선 이어폰 한 쪽을 유진 쪽으로 조용히 내밀어 건네는 삽입 클로즈업 컷. 왼쪽 위는 밋밋한 벤치 목재/아스팔트 여백으로 비워 둔다.",
                    "prompt": (
                        "Clean hand-inked close-up insert over the matte wooden bus stop bench: Doheon's right hand (charcoal jacket cuff visible) "
                        "gently offers ONE classic white wired earphone earbud toward the left side of the frame, clean 5-finger anatomy, "
                        "crisp flat cel shadow cast onto the pale wood grain. Keep the upper-left corner calm for a soft Korean SFX."
                    ),
                    "render_size": [1024, 1024],
                    "camera": {"shot": "CU", "angle": "slight high angle", "lens": "85mm", "position": "three-quarter"},
                    "characters": ["doheon"],
                    "dialogue": [
                        {"speaker": "", "text": "스윽", "type": "sfx", "position": "top-left"},
                    ],
                },
                {
                    "id": "cut_003",
                    "description": "살짝 놀라 곁눈질하는 유진의 감정 근접 컷. 수작업 만화식 가는 빗금 홍조가 뺨에 옅게 번지고 입가가 미세하게 올라간다. 오른쪽 상단은 차분한 노을 하늘 여백으로 비워 둔다.",
                    "prompt": (
                        "Off-center portrait close-up of Yujin glancing softly to the right with a small surprised tender smile, "
                        "subtle hand-drawn diagonal ink blush hatch lines across her cheeks (matte paper feel, NO shiny airbrushed pink), "
                        "hair gently shifted by evening breeze. Plain soft dusk sky and minimal shelter frame on the upper right for lettering."
                    ),
                    "render_size": [1024, 1280],
                    "camera": {"shot": "MCU", "angle": "eye-level", "lens": "85mm", "position": "three-quarter"},
                    "characters": ["yujin"],
                    "dialogue": [
                        {"speaker": "yujin", "text": "...이거, 내가 제일\n좋아하는 노래잖아.", "type": "normal", "position": "top-right"},
                    ],
                },
            ],
        },
    },
    "action-fantasy": {
        "slug": "action-fantasy",
        "name_ko": "액션·판타지",
        "name_en": "Action / Fantasy",
        "summary_ko": "강약 먹선·집중선·흑백 명암 대비와 타격감 효과음을 살린 3컷 역동 스타터",
        "summary_en": "Bold ink silhouettes, crisp slash arcs, and manga speed lines with zero 3D glow slop.",
        "anti_ai_style_prompt": (
            "Dynamic Korean action-fantasy webtoon inked with confident thick-and-thin black brush-pen contours, "
            "high-contrast flat 2-tone cel shading, crisp stark-white ink slash arcs and clean hand-drawn black motion speed lines, "
            "restrained slate-indigo twilight palette punctuated by sharp desaturated violet rift shapes and brushed steel. "
            "NO garish neon beam clutter, NO muddy volumetric smoke, NO 3D-game armor gloss."
        ),
        "layout_profile": {
            "canvas_width": 800,
            "width_ratios": {**_DEFAULT_WIDTH_RATIOS, "impact": 0.90, "action": 1},
            "gap_viewport_ratios": {**_DEFAULT_GAPS, "continuous": 0.028, "beat": 0.055},
            "present_paper": "#f7f7f9",
            "ending_edge_ratio": 0.06,
        },
        "sfx_style": {
            "font_size": 50,
            "angle": -11,
            "ink": "#f9f8fc",
            "halo_ink": "#181523",
            "halo": 4.0,
        },
        "characters": {
            "kael": {
                "description": (
                    "early-20s Korean male hunter with windswept short jet-black hair, sharp calm dark ink eyes, "
                    "matte slate-black knee-length coat over plain dark-grey high-neck top, simple matte brown leather waist belt, "
                    "dark cargo trousers, plain dark laced combat boots, wielding ONE clean unadorned brushed-steel straight longsword"
                ),
                "reference_images": [],
            }
        },
        "episode": {
            "title": "균열 위의 마지막 검",
            "genre": "action-fantasy",
            "anti_ai_craft": True,
            "generation_input_mode": "text_only",
            "cuts": [
                {
                    "id": "cut_001",
                    "description": "해 질 녘 콘크리트 옥상 난간 앞에 선 카엘. 먼 밤하늘에 날카롭고 기하학적인 보라빛 균열 하나가 세로로 벌어져 있다. 화면 상단은 차분한 짙은 남보라 하늘로 비워 둔다.",
                    "prompt": (
                        "Wide establishing shot on a clean flat concrete Seoul rooftop edge at twilight (plain steel railing, simplified distant city blocks, zero signs). "
                        "Kael stands in sharp silhouette-lit three-quarter back view on the lower-left facing a stark angular vertical dark-violet geometric sky rift "
                        "on the mid-right, coat hem catching the wind. Matte ink-heavy cel tones. Keep the upper sky uncluttered for narration."
                    ),
                    "render_size": [1024, 1280],
                    "camera": {"shot": "LS", "angle": "low-angle", "lens": "24mm", "position": "three-quarter back"},
                    "characters": ["kael"],
                    "dialogue": [
                        {"speaker": "", "text": "균열이 닫히기까지, 단 한 번의 베기.", "type": "narration", "position": "top-left"},
                    ],
                },
                {
                    "id": "cut_002",
                    "description": "카엘이 평범한 강철 장검을 힘차게 뽑는 순간의 사선 타격 근접 컷. 흑백 집중선과 날카로운 흰색 검기 궤적이 대각선을 가른다. 왼쪽 위는 효과음 공간으로 비워 둔다.",
                    "prompt": (
                        "High-impact diagonal close-up of Kael drawing his plain brushed-steel longsword across the frame: "
                        "clean black-and-white hand-inked kinetic speed lines, one crisp razor-white ink crescent glint along the blade edge, "
                        "sharp determination in his simple dark ink eyes, crisp 5-finger grip on the leather hilt. "
                        "Keep the upper-left wedge clear dark slate-indigo for a bold Korean SFX."
                    ),
                    "render_size": [1024, 1024],
                    "camera": {"shot": "CU", "angle": "low-angle", "lens": "50mm", "position": "three-quarter"},
                    "characters": ["kael"],
                    "dialogue": [
                        {"speaker": "", "text": "서걱!", "type": "sfx", "position": "top-left"},
                    ],
                },
                {
                    "id": "cut_003",
                    "description": "기울어진 사선 구도로 공중에서 보라빛 균열을 단숨에 갈라 버리는 카엘의 액션 컷. 선명한 흰색 잉크 궤적과 검정 먹선 파편만 남긴다. 상단 오른쪽은 외침 말풍선 공간으로 비워 둔다.",
                    "prompt": (
                        "Dynamic Dutch-angle action panel: Kael leaps forward in mid-air delivering a clean diagonal slash directly through the angular violet sky rift, "
                        "one stark crisp white ink slash ribbon slicing across dark indigo sky, angular black ink debris chips (no blurry smoke clouds, no glowing fog). "
                        "Keep the upper-right dark indigo corner calm for a shout balloon."
                    ),
                    "render_size": [1024, 1280],
                    "camera": {"shot": "MLS", "angle": "low-angle", "lens": "24mm", "position": "three-quarter"},
                    "characters": ["kael"],
                    "dialogue": [
                        {"speaker": "kael", "text": "열려라—!", "type": "shout", "position": "top-right"},
                    ],
                },
            ],
        },
    },
    "mystery-thriller": {
        "slug": "mystery-thriller",
        "name_ko": "미스터리·스릴러",
        "name_en": "Mystery / Thriller",
        "summary_ko": "굵은 먹 그림자·펜 크로스해칭·차가운 녹회색 톤으로 긴장을 조이는 3컷 스타터",
        "summary_en": "Heavy black ink spotting, pen crosshatching, and restrained cold-slate suspense.",
        "anti_ai_style_prompt": (
            "Tense Korean mystery-thriller manhwa drawn with taut sharp black ink lines, dramatic solid black shadow spotting, "
            "fine manual pen crosshatching in dark corners, matte flat desaturated cold grey-teal and sickly pale fluorescent palette. "
            "Zero glossy horror slime, zero chaotic lens flares, zero unreadable text or door numbers."
        ),
        "layout_profile": {
            "canvas_width": 800,
            "width_ratios": {**_DEFAULT_WIDTH_RATIOS, "insert": 0.76, "emotion": 0.84},
            "gap_viewport_ratios": {**_DEFAULT_GAPS, "continuous": 0.05, "beat": 0.095},
            "present_paper": "#ffffff",
            "ending_edge_ratio": 0.08,
        },
        "sfx_style": {
            "font_size": 34,
            "angle": -4,
            "ink": "#e9edf0",
            "halo_ink": "#15191f",
            "halo": 3.0,
        },
        "characters": {
            "jinwoo": {
                "description": (
                    "late-20s Korean detective with short slightly tousled black hair, tired sharp dark ink eyes, "
                    "matte dark charcoal trench coat with collar turned slightly up over plain black turtleneck, "
                    "dark wool trousers, dark leather dress shoes"
                ),
                "reference_images": [],
            }
        },
        "episode": {
            "title": "403호의 멈춘 시계",
            "genre": "mystery-thriller",
            "anti_ai_craft": True,
            "generation_input_mode": "text_only",
            "cuts": [
                {
                    "id": "cut_001",
                    "description": "조용한 낡은 아파트 복도. 깜빡이는 차가운 천장 형광등 아래 짙은 철문 앞에 선 진우. 문에 숫자나 글자는 그리지 않는다. 상단 왼쪽은 무거운 천장/벽 그림자로 비워 둔다.",
                    "prompt": (
                        "Silent narrow old Korean apartment corridor rendered in stark architectural ink perspective, cold muted grey-teal fluorescent tube overhead, "
                        "deep black ink shadow bands along the walls. Jinwoo pauses in front of a plain unmarked dark-slate metal apartment door "
                        "(NO door numbers, NO stickers, NO text anywhere). Keep the upper-left dark ceiling shadow calm for narration."
                    ),
                    "render_size": [1024, 1280],
                    "camera": {"shot": "MLS", "angle": "eye-level", "lens": "35mm", "position": "three-quarter back"},
                    "characters": ["jinwoo"],
                    "dialogue": [
                        {"speaker": "", "text": "신고 시간보다 십 분 먼저,\n불이 꺼져 있었다.", "type": "narration", "position": "top-left"},
                    ],
                },
                {
                    "id": "cut_002",
                    "description": "차가운 회색 리놀륨 바닥 위 젖은 발자국 하나 옆에 떨어진 금 간 은색 아날로그 손목시계. 정교한 펜 크로스해칭을 넣은 수직 부감 삽입 컷. 상단 우측은 어두운 바닥 여백으로 비워 둔다.",
                    "prompt": (
                        "Tight overhead insert shot on cold flat grey apartment linoleum: one crisp wet dark shoeprint next to a dropped "
                        "cracked silver analog wristwatch (clean simple tick marks, NO numbers, NO brand logo text, stopped hands). "
                        "Stark solid black shadow cast across the lower corner with crisp hand-inked pen crosshatching. "
                        "Keep the upper-right dark grey floor uncluttered for a quiet Korean SFX."
                    ),
                    "render_size": [1024, 1024],
                    "camera": {"shot": "CU", "angle": "bird's-eye view", "lens": "50mm", "position": "front"},
                    "characters": [],
                    "dialogue": [
                        {"speaker": "", "text": "똑— 딱—", "type": "sfx", "position": "top-right"},
                    ],
                },
                {
                    "id": "cut_003",
                    "description": "얼굴 절반이 굵은 먹 그림자에 잠긴 채 가늘게 뜬 눈으로 시계를 내려다보는 진우의 로우키 근접 컷. 오른쪽 위는 무거운 검정/회청색 그림자 여백으로 비워 둔다.",
                    "prompt": (
                        "Low-key tight close-up of Jinwoo's face looking sharply down-left with narrowed watchful dark ink eyes, "
                        "half of his face sliced cleanly by crisp solid black comic ink shadow (no soft smudge gradient), "
                        "trench coat collar raised against the cold corridor air. Keep the upper-right dark shadow area clean for a thought balloon."
                    ),
                    "render_size": [1024, 1280],
                    "camera": {"shot": "CU", "angle": "eye-level", "lens": "85mm", "position": "three-quarter"},
                    "characters": ["jinwoo"],
                    "dialogue": [
                        {"speaker": "jinwoo", "text": "시계는 아직...\n멈추지 않았어.", "type": "thought", "position": "top-right"},
                    ],
                },
            ],
        },
    },
    "sf-cyberpunk": {
        "slug": "sf-cyberpunk",
        "name_ko": "SF·사이버펑크",
        "name_en": "Sci-Fi / Cyberpunk",
        "summary_ko": "정밀 제도선·미니멀 매트 강철·절제된 시안/오렌지 포인트로 AI 네온 난립을 배제한 3컷 스타터",
        "summary_en": "Architectural drafting linework, matte steel tones, and restrained cyan/orange accents.",
        "anti_ai_style_prompt": (
            "Sleek minimalist Korean sci-fi webtoon drawn with crisp architectural technical-pen linework, matte flat 2-tone cel shading, "
            "restrained slate-charcoal and brushed titanium-grey palette punctuated ONLY by tiny crisp burnt-orange and cyan indicator accents. "
            "Clean geometric industrial paneling. STRICTLY NO rainbow neon clutter, NO floating hologram gibberish, NO glowing circuit spaghetti, NO text or HUD numbers."
        ),
        "layout_profile": {
            "canvas_width": 800,
            "width_ratios": {**_DEFAULT_WIDTH_RATIOS, "insert": 0.78, "reveal": 1},
            "gap_viewport_ratios": {**_DEFAULT_GAPS, "continuous": 0.036, "beat": 0.07},
            "present_paper": "#f5f7f9",
            "ending_edge_ratio": 0.09,
        },
        "sfx_style": {
            "font_size": 40,
            "angle": -6,
            "ink": "#b8f4ff",
            "halo_ink": "#15202b",
            "halo": 3.2,
        },
        "characters": {
            "nova": {
                "description": (
                    "mid-20s Korean female orbital courier with sharp chin-length silver-grey bob hair, cool simple dark ink eyes, "
                    "matte charcoal-slate utility jacket featuring ONE clean burnt-orange stripe across the left shoulder seam, "
                    "plain dark turtleneck underneath, matte black fingerless gloves, dark tactical trousers, matte grey boots"
                ),
                "reference_images": [],
            }
        },
        "episode": {
            "title": "궤도역 7번 플랫폼",
            "genre": "sf-cyberpunk",
            "anti_ai_craft": True,
            "generation_input_mode": "text_only",
            "cuts": [
                {
                    "id": "cut_001",
                    "description": "거대한 기하학적 통유리 창 너머 푸른 지구 곡선이 보이는 미니멀한 궤도역 승강장. 노바가 혼자 조용히 창밖을 바라본다. 상단 왼쪽은 차분한 어두운 천장/우주 여백으로 비워 둔다.",
                    "prompt": (
                        "Minimalist matte-steel orbital transit station platform with crisp architectural drafting lines and tall geometric glass windows "
                        "framing a clean curved blue Earth horizon in flat deep-space navy (ZERO signs, ZERO hologram text, ZERO station numbers, ZERO neon spam). "
                        "Nova stands alone on the lower-right looking calmly out the window in three-quarter back view. Leave upper-left deep space sky calm for lettering."
                    ),
                    "render_size": [1024, 1280],
                    "camera": {"shot": "LS", "angle": "eye-level", "lens": "28mm", "position": "three-quarter back"},
                    "characters": ["nova"],
                    "dialogue": [
                        {"speaker": "", "text": "고도 사백 킬로미터,\n오늘의 마지막 환승.", "type": "narration", "position": "top-left"},
                    ],
                },
                {
                    "id": "cut_002",
                    "description": "검은 반장갑을 낀 노바의 손이 브러시드 티타늄 데이터 카트리지를 어두운 콘솔 슬롯에 정확히 끼우는 클로즈업 삽입 컷. 작은 시안 LED 하나만 깔끔하게 켜진다. 상단 오른쪽은 효과음 공간으로 비워 둔다.",
                    "prompt": (
                        "Crisp mechanical close-up insert: Nova's matte-black fingerless-gloved hand (clean 5-finger anatomy, burnt-orange cuff seam) "
                        "firmly clicking a sleek unadorned brushed-titanium rectangular data cartridge into a clean dark-matte console slot. "
                        "Exactly ONE tiny crisp cyan LED bar lights up cleanly beside the slot (no screen text, no icons, no glowing fog). "
                        "Keep the upper-right dark console wall uncluttered for a Korean SFX."
                    ),
                    "render_size": [1024, 1024],
                    "camera": {"shot": "CU", "angle": "slight high angle", "lens": "85mm", "position": "three-quarter"},
                    "characters": ["nova"],
                    "dialogue": [
                        {"speaker": "", "text": "철컥", "type": "sfx", "position": "top-right"},
                    ],
                },
                {
                    "id": "cut_003",
                    "description": "유리벽 바깥으로 매끄러운 무광 흰색 자기부상 셔틀이 소리 없이 미끄러져 들어오는 로우앵글 원경 컷. 상단은 차분한 짙은 우주빛 여백, 하단은 평탄한 승강장 바닥으로 열어 둔다.",
                    "prompt": (
                        "Clean low-angle wide reveal along the orbital platform edge: a sleek unadorned matte-white geometric maglev shuttle "
                        "glides silently beside the tall window frame against the crisp curved blue Earth rim and deep matte navy space "
                        "(NO decals, NO serial numbers, NO lens flares). Nova stands calmly near the lower-left edge watching it arrive. "
                        "Keep upper-right deep space calm for closing narration."
                    ),
                    "render_size": [1024, 1280],
                    "camera": {"shot": "LS", "angle": "low-angle", "lens": "28mm", "position": "three-quarter"},
                    "characters": ["nova"],
                    "dialogue": [
                        {"speaker": "nova", "text": "늦지 않았네.\n출발하자.", "type": "normal", "position": "top-right"},
                    ],
                },
            ],
        },
    },
    "comedy": {
        "slug": "comedy",
        "name_ko": "개그·코미디",
        "name_en": "Comedy",
        "summary_ko": "경쾌한 굵은 외곽선·수작업 반짝선·과장된 데포르메와 집중선으로 반전 템포를 살린 3컷 스타터",
        "summary_en": "Punchy cartoon outlines, crisp comic shine/wiggle lines, and deadpan timing.",
        "anti_ai_style_prompt": (
            "Bright lively Korean gag/comedy webtoon drawn with punchy rounded black G-pen outlines, flat vibrant matte 2-tone cel colors, "
            "expressive simplified cartoon exaggeration, crisp hand-drawn comic shine lines, wiggly aroma lines, and bold black radial speed lines. "
            "Clean flat kitchen background. Strictly NO realistic lighting, NO glossy skin, NO text or food-box logos."
        ),
        "layout_profile": {
            "canvas_width": 800,
            "width_ratios": {**_DEFAULT_WIDTH_RATIOS, "reaction": 0.84, "impact": 0.96},
            "gap_viewport_ratios": {**_DEFAULT_GAPS, "continuous": 0.032, "beat": 0.06},
            "present_paper": "#ffffff",
            "ending_edge_ratio": 0.05,
        },
        "sfx_style": {
            "font_size": 42,
            "angle": -9,
            "ink": "#ff6a26",
            "halo_ink": "#fffdf7",
            "halo": 3.5,
        },
        "characters": {
            "minsu": {
                "description": (
                    "early-20s Korean guy with lively spiky dark-brown hair, expressive thick eyebrows, simple energetic ink eyes, "
                    "matte forest-green pullover hoodie (strings untied, clean front pocket), heather-grey sweatpants, "
                    "comically dramatic earnest facial expressions"
                ),
                "reference_images": [],
            }
        },
        "episode": {
            "title": "다이어트는 내일부터",
            "genre": "comedy",
            "anti_ai_craft": True,
            "generation_input_mode": "text_only",
            "cuts": [
                {
                    "id": "cut_001",
                    "description": "밝은 주방 식탁 앞에서 아주 진지하고 비장한 영웅 포즈로 작은 흰색 샐러드 그릇을 치켜든 민수. 배경에 수작업 만화식 반짝선만 깔끔하게 그려진다. 상단 오른쪽은 대사 여백으로 비워 둔다.",
                    "prompt": (
                        "Clean bright Korean apartment kitchen drawn with crisp flat pastel tiles and simple wooden table (no labels, no magnets with text). "
                        "Minsu strikes an absurdly heroic overly serious anime-parody pose holding up ONE tiny plain white bowl of green lettuce salad with both hands, "
                        "minimal hand-drawn white-and-black ink shine bursts behind him. Keep the upper-right wall calm and bright cream for a speech balloon."
                    ),
                    "render_size": [1024, 1280],
                    "camera": {"shot": "MS", "angle": "low-angle", "lens": "35mm", "position": "three-quarter"},
                    "characters": ["minsu"],
                    "dialogue": [
                        {"speaker": "minsu", "text": "오늘부터 완벽한\n식단 관리 돌입이다.", "type": "normal", "position": "top-right"},
                    ],
                },
                {
                    "id": "cut_002",
                    "description": "작은 샐러드 그릇 바로 옆 식탁 위로 바삭한 황금빛 치킨이 담긴 무지 배달 상자가 조용히 미끄러져 들어오는 코믹 정적 컷. 상자 위에 손으로 그린 꾸불꾸불한 향기 선이 올라온다. 왼쪽 위는 효과음 공간으로 비워 둔다.",
                    "prompt": (
                        "Deadpan comedic tight close-up on the clean pale wooden kitchen table: beside the tiny plain white bowl of lettuce salad on the left, "
                        "an open plain unmarked kraft-yellow delivery box full of crispy golden fried chicken drumsticks (ZERO logos, ZERO text, ZERO stickers) "
                        "slides in from the right edge with simple hand-drawn black squiggly warm aroma lines rising above it. "
                        "Keep the upper-left bright wall plain for a Korean SFX."
                    ),
                    "render_size": [1024, 1024],
                    "camera": {"shot": "CU", "angle": "eye-level", "lens": "50mm", "position": "front"},
                    "characters": [],
                    "dialogue": [
                        {"speaker": "", "text": "스르륵...", "type": "sfx", "position": "top-left"},
                    ],
                },
                {
                    "id": "cut_003",
                    "description": "강렬한 흑백 방사선 집중선 속에서 감격의 눈물을 반짝이며 닭다리를 양손으로 격렬하게 베어 무는 민수의 과장 코믹 반전 컷. 상단 왼쪽은 외침 말풍선 공간으로 비워 둔다.",
                    "prompt": (
                        "Hilariously exaggerated Korean gag-webtoon climax panel: Minsu instantly abandons the salad and passionately chomps down on a crispy golden fried chicken drumstick "
                        "held in both hands, comically sparkling determined eyes with dramatic cartoon sweat/tear drops, stark black-and-white hand-inked radial action lines bursting behind him. "
                        "Keep the upper-left wedge clear pale cream for a bold shout balloon."
                    ),
                    "render_size": [1024, 1280],
                    "camera": {"shot": "MCU", "angle": "low-angle", "lens": "35mm", "position": "front"},
                    "characters": ["minsu"],
                    "dialogue": [
                        {"speaker": "minsu", "text": "단백질 보충이야!!", "type": "shout", "position": "top-left"},
                    ],
                },
            ],
        },
    },
}


def list_genres() -> list[dict[str, object]]:
    """Return lightweight metadata for all supported starter genres."""
    return [
        {
            "slug": preset["slug"],
            "name_ko": preset["name_ko"],
            "name_en": preset["name_en"],
            "summary_ko": preset["summary_ko"],
            "summary_en": preset["summary_en"],
            "title": preset["episode"]["title"],
            "cut_count": len(preset["episode"]["cuts"]),
            "init_command": f'python -m src init workspace/local/{preset["slug"]} --genre {preset["slug"]}',
        }
        for preset in GENRE_PRESETS.values()
    ]


def get_genre(slug: str) -> dict[str, object]:
    """Return a deep copy of the named genre preset or raise ValueError."""
    if not isinstance(slug, str) or slug not in GENRE_PRESETS:
        supported = ", ".join(GENRE_PRESETS)
        raise ValueError(f"Unknown genre {slug!r}; choose one of: {supported}")
    return copy.deepcopy(GENRE_PRESETS[slug])


def anti_ai_prompt_block(genre_slug: str | None = None) -> str:
    """Return the anti-AI-look hand-drawn craft block, optionally specialized for a genre."""
    lines = [ANTI_AI_CRAFT_BASELINE]
    if genre_slug and genre_slug in GENRE_PRESETS:
        lines.append("Genre craft style: " + str(GENRE_PRESETS[genre_slug]["anti_ai_style_prompt"]))
    return "\n".join(lines)
