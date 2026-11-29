# 성장 다시 조사 v2 — 작은 팀 2D 게임에서 찾은 "핵심 재미 한 가지" (2026-11-29)

- 조사와 제안만 담는다. `src/`·그림은 바꾸지 않았다. **[사실]** = 출처나 우리 코드로 확인, **[추정]** = 출처를 바탕으로 한 판단, **[제안]** = 우리 게임용 안(사용자 미결정).
- 먼저 읽은 것: `AGENTS.md`, `docs/COLLAB_BOARD.md`, `src/growth.py`(카드 8장: 연사 개조·확장 탄창·빠른 장전·관통탄·레이저·방탄 조끼·운동화·날 세운 칼, 대부분 -20%/+10%/+2 같은 숫자, 각 3단계, XP_FIRST 6·XP_STEP 1.5, 결정 60초 뒤 사라짐), 앞선 조사 `docs/research/GROWTH_DESIGN_2026-11-29.md`.
- 앞선 조사와 다른 점: 큰 게임(Tarkov·RE4·Hades) 대신 **1~4명이 만든 2D 게임**만 본다. "+10~20% 카드"를 더 다듬는 쪽이 아니라 **카드 한 장이 놀이 방식을 바꾸는가**를 기준으로 본다.

## 0. 한눈에 보기

| 후보 | 한 줄 | 참고 게임(팀 규모) | 우리에게 이미 있는 것 | 개발량 | 뱀서류 위험 |
|---|---|---|---|---|---|
| **① 방사능 변이** | 레벨업 = 몸이 변함. 카드 한 장이 **규칙 하나**를 바꿈(숫자 아님) | Nuclear Throne(Vlambeer 2~3명) | 방사능 결정·카드 3장·초록 피폭색 | 코드 2세션 · 그림 카드 그림 8~10장 + 주인공 초록 빛 1장 | 낮음(판당 5~6장, 자동 공격 없음) |
| **② 대가 붙은 변이** | 좋은 효과에 **나쁜 점 하나**가 같이 붙음(대부분 "소리"·"피") | Crimsonland 퍽, Death Road to Canada 특성, Darkwood 부정 기술 | 총소리 범위 반응·위험 구역 | ①에 덧붙여 코드 +0.5세션 · 그림 0 | 아주 낮음(강해질수록 더 위험) |
| **③ 결정은 위험한 곳에** | 결정이 빨리 사라지고, 큰 소리·위험 구역 처치일수록 많이 나옴 → **강해지려면 들어가야 함** | Nuclear Throne(라드가 사라져 앞으로 나가게 함) | 결정 수명 60초, 총소리 규칙, 위험 구역 밀도 | 코드 0.5세션 · 그림 0 | 낮음 |
| **④ 장전이 손맛** | 무한 탄약이라 **장전이 유일한 리듬** → 박자 맞춘 장전(액티브 장전)과 그걸 키우는 카드 | Synthetik(작은 팀, 장전·고장 관리) | 무한 탄약·탄창·빠른 장전 카드 | 코드 1세션 · 그림 장전 막대 UI 1장 | 없음 |
| ⑤ 라이플이 익숙해짐 | 같은 총으로 오래 쏠수록 "손에 익음" 작은 해금 | Synthetik 숙련(실제로는 표시뿐) | 라이플 주무기 | 코드 1세션 | 낮지만 체감 약함 → **비추천** |

**추천 [제안]: ①+②+③을 한 묶음 「방사능 변이」로.** ④는 여유 있으면 따로. 이유는 6장.

## 1. 앞선 안이 왜 설레지 않았나 [추정]

- 카드 8장 중 6장이 "-20%, +10%" 같은 **숫자**다. 숫자는 화면에 안 보이고 몸으로도 잘 안 느껴진다. "연사 개조 1단계(누르고 있으면 자동 사격)"만 놀이 방식이 바뀌는 카드다 — 우리 카드 중 가장 체감되는 것이 이미 이 종류라는 점이 근거다.
- 줄인 안(부품 3개)은 "무엇을 하게 되나"가 아니라 "얼마나 세지나"를 다뤘다. 작은 규모에서는 장 수를 줄이는 대신 **한 장의 무게**를 올려야 한다.

## 2. 작은 팀 게임 조사 — "이 성장이 왜 재밌었나"

### 2.1 Nuclear Throne (Vlambeer, 2015) — 변이
- [사실] 변이는 약 30종이고, 레벨업 때 무작위 4개 중 하나를 고른다. 비평에서 "변이는 이미 하고 있는 플레이를 밀어준다"는 평이 있다. 실용·상황용·그냥 재미있는 것이 섞여 있다. 출처: [PC Gamer](https://pcgamer.com/why-nuclear-throne-is-still-the-best-roguelike-around), [PlayStation Blog](https://blog.playstation.com/?p=132449), [Wikipedia](https://en.wikipedia.org/wiki/Nuclear_Throne)
- [사실] Vlambeer는 게임 손맛(game feel)으로 유명한 2~3인 팀이다. 출처: [PC Gamer 리뷰](https://pcgamer.com/nuclear-throne-review), [GamesBeat 인터뷰](https://gamesbeat.com/?p=106881)
- [추정] 재미 핵심 셋: (a) 판당 레벨이 10번 정도로 **적다**, (b) 각 변이가 **규칙**을 바꾼다(예: 탄약이 줄면 더 나옴, 체력이 낮으면 강해짐), (c) 경험치인 "라드"를 적이 떨어뜨리고 **오래 두면 사라져서** 앞으로 나가게 만든다. 우리 "방사능 결정"과 이름·구조가 거의 같다 — 가장 바로 가져올 수 있는 참고다.

### 2.2 Crimsonland (10tons, 탑뷰 슈터) — 퍽
- [사실] 레벨업 때 퍽 여러 개 중 하나. 일부 퍽에는 단점이 붙어 있다(위험과 보상). 플레이어 평에는 "쓸모없는 퍽에 1~2개 낭비된다", "궁합 좋은 퍽이 같이 나와도 하나만 고를 수 있다"는 불만이 있다. 출처: [퍽 정리(커뮤니티 문서)](https://www.mintlify.com/banteg/crimson/mechanics/combat/perks), [Steam 토론](https://steamcommunity.com/app/262830/discussions/0/154641879446891818)
- [추정] 배울 점: **쓸모없는 카드가 섞이면 실망**이 크다. 카드 수를 줄이고 모든 카드를 "이번 판에 이걸로 놀 수 있겠다" 싶게 만든다. "같이 나왔는데 하나만" 아쉬움은 오히려 다음 판을 하게 만드는 긴장으로도 쓸 수 있다.

### 2.3 Death Road to Canada (Rocketcat, 2명) — 특성
- [사실] 개발은 2명(Kepa Auwae 기획·글, Paul Pridham 엔진). 퍽은 기술·장비를, 특성은 기술 점수와 **성격**을 준다. 커뮤니티 정리: 퍽은 돕기만 하지만 특성은 **나쁜 효과**가 붙을 수 있다. 출처: [Nintendo Life 인터뷰](https://www.nintendolife.com/news/2018/03/feature_road_tripping_with_death_road_to_canadas_rocketcat_games), [Gamers Decide](https://gamersdecide.com/articles/death-road-to-canada-best-perks)
- [추정] 배울 점: 2명이 만든 좀비 게임에서도 "나쁜 점이 붙은 특성"이 캐릭터를 기억에 남게 한다. 숫자가 아니라 **이야기 한 줄**(예: "겁쟁이")이 체감을 만든다.

### 2.4 Darkwood (Acid Wizard, 3명) — 부정 기술
- [사실] 탑뷰 생존 공포. 3단계 부정 기술이 있어 예: "약한 폐"는 완전히 지친 뒤 체력(스태미나) 회복을 늦춘다. 출처: [TV Tropes](https://tvtropes.org/pmwiki/pmwiki.php/VideoGame/Darkwood)
- [추정] 생존 공포에서는 "강해짐 = 대가"가 긴장을 지킨다. 우리 "뱀서류 경계"와 같은 방향이다.

### 2.5 Enter the Gungeon (Dodge Roll, 4명) — 시너지와 "슬롯머신" 경계
- [사실] 대형 업데이트에서 총·아이템끼리 반응하는 시너지를 크게 고쳤다. 개발자는 10주년에 요즘 로그라이크가 슬롯머신처럼 변해 간다고 비판했다. 출처: [PlayStation Blog](https://blog.playstation.com/archive/2018/07/19/dodge-roll-details-all-the-changes-coming-to-its-ps4-shooter-enter-the-gungeon-with-todays-epic-update/), [PC Gamer 10주년](https://pcgamer.com/games/roguelike/as-enter-the-gungeon-celebrates-its-10th-anniversary-its-creators-have-some-choice-words-for-the-modern-roguelike-were-seeing-it-mutate-to-the-version-of-itself-that-popularity-obfuscates), [Kotaku](https://kotaku.com/enter-the-gungeon-balatro-vampire-survivors-roguelikes-gambling-dodge-roll-cash-grab-2000690804)
- [추정] 시너지 수백 개는 우리 규모가 아니다. 대신 변이 2장이 만날 때 **한 쌍만** 특별히 반응하게 하면 "알아챘다!" 순간을 싸게 얻는다.

### 2.6 Synthetik (Flow Fire, 작은 팀) — 총 다루기
- [사실] 총이 가끔 걸리고(고장), 풀면 탄창이 다시 찬다. 총 숙련도는 판을 넘어 쌓이지만 위키에 따르면 **사용량 표시뿐**이다. 출처: [공식 무기 설명](https://www.synthetikgame.com/weapons), [팬 위키](https://synthetik.fandom.com/wiki/Weapons?oldid=4418)
- [추정] 재미는 숙련 숫자가 아니라 **장전·고장 처리라는 손동작**에서 나왔다. 우리는 탄약이 무한이라 장전이 유일한 자원 관리다 → 후보 ④의 근거. 숙련도(⑤)는 체감이 약하다는 근거이기도 하다.

### 2.7 20 Minutes Till Dawn (flanne, 1명) — 비교용
- [사실] 업그레이드 나무 20여 개, 1단계를 고르면 2·3단계가 열린다. 리뷰는 빌드는 좋지만 "기본 놀이가 변하지 않는다"고 지적. 출처: [위키](https://20-minutes-till-dawn.fandom.com/wiki/Upgrades), [Softpedia 리뷰](https://www.softpedia.com/reviews/games/pc/20-minutes-till-dawn-review-537336.shtml)
- [추정] 1인 개발도 성장 가지 구조는 만들 수 있지만, 판이 길고 업그레이드가 많으면 뱀서류가 된다. 우리가 피할 쪽.

### 2.8 Brotato — 비교용
- [사실] 1인 개발(Thomas Gervraud), 앞서 해보기 중 100만 장 판매. 아이템 설계에 대한 개발자 글은 찾지 못했다(같은 작은 팀 사례로 Hopoo: "아이템 효과에 선택을 섞고 싶다"). 출처: [Wikipedia](https://en.wikipedia.com/wiki/Brotato), [Game Developer — Risk of Rain 2](https://www.gamedeveloper.com/disciplines/how-moving-from-2d-to-3d-shaped-the-design-of-i-risk-of-rain-2-i-)
- 조사 한계: Hotline Miami·Teleglitch·Halls of Torment·Soulstone·Cult of the Lamb·Wizard of Legend는 이번에 근거 있는 개발자 글을 찾지 못해 넣지 않았다.

## 3. 짧은 이론 [추정]

- **체감 조건 3가지**: 눈에 보임(주인공·탄·소리가 변함) / 하는 짓이 바뀜(새 버튼 쓰임, 새 위치 선호) / 대가가 있음(위험이 같이 올라 긴장 유지).
- **적은 선택**: 판당 5~6번, 매번 "이번 판 성격"을 정하는 선택. 같은 카드 3단계 쌓기(지금 구조)는 선택을 숫자 올리기로 만든다 → 단계 대신 **서로 다른 카드**.
- **힘 곡선 대 생존 긴장**: 뱀서류는 힘이 적을 앞지르는 게 재미. 우리는 "강해졌지만 여전히 무섭다"가 목표 → 힘을 주면 소리·피 같은 대가로 긴장을 되돌린다(후보 ②).

## 4. 후보 자세히

### ① 방사능 변이 — 카드 한 장 = 규칙 하나 [제안]
- **장면**: 결정 6개째를 먹자 화면이 하얘지고 카드 3장이 뒤집힌다. "피 냄새: 피가 절반 아래면 장전이 두 배 빠름". 고르자 주인공 몸에 초록 핏줄이 한 번 번진다. 다음 싸움부터 일부러 피를 아끼지 않고 들어가게 된다 — **노는 법이 바뀐다.**
- **카드 예(8~10장 중 판당 5~6장)**:
  - 마지막 한 발: 탄창의 마지막 탄은 피해 3배, 맞으면 크게 밀침
  - 피 냄새: 체력 절반 아래면 장전 2배 빠름, 이동 +15%
  - 뼈 속 납: 맞으면 짧게 주변 좀비를 밀어냄(지금 레벨업 빛 밀어내기 재사용)
  - 관통 심장: 관통한 탄이 다음 적에서 피해가 오름
  - 죽은 자의 눈: 소리 범위 밖 좀비도 윤곽이 보임
  - 숨 참기: 멈춰 있으면 탄 퍼짐 0, 첫 발 피해 +50%
  - 녹색 피: 처치하면 결정이 1개 더, 대신 결정이 더 빨리 사라짐
  - 지금 카드 중 "연사 개조"는 이 형태로 유지, 숫자 카드(조끼·운동화·장전)는 1~2장만 남겨 "쉬운 선택"으로
- **연결**: 이름(방사능 결정)·초록 피폭색(ART_BIBLE)·카드 뒤집기 연출(`growth.py` CARD_FLIP 등) 그대로. 단계(max 3) 대신 카드마다 1장.
- **개발량**: Claude 2세션(카드 효과 8~10개 + 검사), GPT 카드 그림 8~10장(작은 아이콘) + 주인공 변이 빛 덧그림 1장.
- **뱀서류 위험**: 낮음. 자동 공격·투사체 폭증 없음, 판당 선택 5~6번.

### ② 대가 붙은 변이 [제안]
- **장면**: "울리는 총성: 피해 +40%, 대신 총소리 범위 1.5배". 고르면 세지만, 쏠 때마다 골목 끝의 좀비까지 고개를 돌린다. "세졌는데 더 무섭다."
- **대가는 거의 다 우리 규칙으로**: 총소리 범위 증가 / 결정 수명 감소 / 최대 체력 -1 / 걷는 소리 증가. 새 시스템 없이 숫자 하나씩만 바꾼다.
- **비율**: 카드 3장 중 1장은 대가 붙은 강한 카드(Darkwood·Death Road식). 쉬운 카드와 강한 대가 카드를 견주는 선택이 생긴다.
- **개발량**: ①에 +0.5세션, 그림 0(카드 테두리 색 하나).
- **뱀서류 위험**: 아주 낮음.

### ③ 결정은 위험한 곳에 [제안]
- **장면**: 위험 구역 안에서 쓰러뜨린 좀비가 결정 2~3개를 흘린다. 무리가 몰려오는데 결정이 깜빡이며 사라지기 시작 — 들어가서 줍느냐, 물러나느냐.
- **근거**: Nuclear Throne의 사라지는 라드가 플레이어를 앞으로 밀어낸다(2.1).
- **연결**: `CRYSTAL_LIFE` 60초 → 15~20초 + 마지막 5초 깜빡임, 위험 구역·큰 소리로 끌어온 좀비 처치 시 결정 +1. 총소리 규칙이 "일부러 크게 쏴서 모으기"라는 선택이 된다.
- **개발량**: 0.5세션, 그림 0.
- **뱀서류 위험**: 낮음. 오히려 "자석으로 다 빨아들이기"를 막는다(MAGNET은 짧게 유지).

### ④ 장전이 손맛 [제안]
- **장면**: R을 누르면 탄창 막대에 작은 칸이 나타난다. 칸에 맞춰 다시 누르면 철컥 소리와 함께 즉시 장전 + 다음 탄창 첫 발 강화. 놓치면 걸려서 더 늦다.
- **근거**: Synthetik의 장전·고장 처리 손동작(2.6). 무한 탄약인 우리에게 장전은 유일한 리듬.
- **연결**: `RELOAD_TIME` 1.2초, "빠른 장전" 카드를 "장전 칸 넓어짐/두 번째 칸"으로 바꿀 수 있음. 라이플 장전 동작 그림과 맞물림.
- **개발량**: 1세션, GPT 장전 막대 UI 1장(생존 키트 금속판 풍).
- **뱀서류 위험**: 없음. 단, 성장 자체라기보다 **매 순간 손맛**이라 성장 고민과 따로 진행 가능.

### ⑤ 라이플 숙련 — 비추천 [추정]
- Synthetik에서도 숙련 숫자는 표시뿐이었다. 학교 과제의 짧은 판에서 판을 넘는 성장은 체감 시간이 부족하다.

## 5. 숫자 맞추기 [제안]
- 판당 레벨업 5~6번(지금 목표 9번에서 줄임): 예를 들어 XP_FIRST 8, XP_STEP 3 정도부터 시험. 대신 ③으로 위험 구역에서 빨리 모을 수 있게.
- 같은 카드 단계 없음(1장씩). 이미 가진 카드는 다시 안 나옴.

## 6. 추천과 이유 [제안]

**「방사능 변이」 = ① + ② + ③ 한 묶음.**
- 우리 게임에 이미 있는 이름(방사능 결정)·색(피폭 초록)·규칙(총소리·위험 구역)을 그대로 성장의 재료로 쓴다 → 새 시스템이 아니라 **있는 것을 엮는** 일이라 규모에 맞다(코드 약 3세션, 그림 카드 8~10장 + 빛 1장).
- 체감 조건 3가지를 다 채운다: 몸에 빛이 번짐(눈), 노는 법이 바뀜(규칙 카드), 대가로 긴장 유지(소리·피).
- 뱀서류와의 차이가 분명하다: 레벨업이 적고, 강해질수록 더 시끄럽고 위험하다.
- 앞선 안(+10~20%, 부품 3개)과 달리 "받은 순간 무엇을 하고 싶어지는가"가 카드마다 있다.

## 7. 사용자에게 물을 것
1. 카드가 "숫자(-20%)" 대신 **"규칙 하나를 바꾸는 변이"**가 되는 방향, 마음에 드나요? (예: "마지막 한 발 3배", "피 절반 아래면 장전 2배")
2. 강한 카드에 **대가(총소리 더 커짐, 결정 빨리 사라짐 등)**가 붙는 것, 괜찮나요 아니면 대가 없는 카드만?
3. 레벨업을 판당 **9번 → 5~6번**으로 줄이고 한 장을 더 무겁게 하는 것, 괜찮나요?

## 출처
- Nuclear Throne: https://pcgamer.com/why-nuclear-throne-is-still-the-best-roguelike-around · https://blog.playstation.com/?p=132449 · https://en.wikipedia.org/wiki/Nuclear_Throne · https://pcgamer.com/nuclear-throne-review · https://gamesbeat.com/?p=106881
- Crimsonland: https://www.mintlify.com/banteg/crimson/mechanics/combat/perks · https://steamcommunity.com/app/262830/discussions/0/154641879446891818
- Death Road to Canada: https://www.nintendolife.com/news/2018/03/feature_road_tripping_with_death_road_to_canadas_rocketcat_games · https://gamersdecide.com/articles/death-road-to-canada-best-perks
- Darkwood: https://tvtropes.org/pmwiki/pmwiki.php/VideoGame/Darkwood
- Enter the Gungeon: https://blog.playstation.com/archive/2018/07/19/dodge-roll-details-all-the-changes-coming-to-its-ps4-shooter-enter-the-gungeon-with-todays-epic-update/ · https://pcgamer.com/games/roguelike/as-enter-the-gungeon-celebrates-its-10th-anniversary-its-creators-have-some-choice-words-for-the-modern-roguelike-were-seeing-it-mutate-to-the-version-of-itself-that-popularity-obfuscates · https://kotaku.com/enter-the-gungeon-balatro-vampire-survivors-roguelikes-gambling-dodge-roll-cash-grab-2000690804
- Synthetik: https://www.synthetikgame.com/weapons · https://synthetik.fandom.com/wiki/Weapons?oldid=4418
- 20 Minutes Till Dawn: https://20-minutes-till-dawn.fandom.com/wiki/Upgrades · https://www.softpedia.com/reviews/games/pc/20-minutes-till-dawn-review-537336.shtml
- Brotato / Hopoo: https://en.wikipedia.com/wiki/Brotato · https://www.gamedeveloper.com/disciplines/how-moving-from-2d-to-3d-shaped-the-design-of-i-risk-of-rain-2-i-
