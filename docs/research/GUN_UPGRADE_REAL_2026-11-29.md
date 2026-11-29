# 현실적인 총 강화 조사 — "조금씩 손보는 총" (2026-11-29)

사용자 말: "총 강화하는게 갑자기 막 너무 업그레이드 되면 현실성이 너무 없으니까 그거에 맞춰서 좀 뭔가 되면 좋겠는데".
앞선 조사(`GROWTH_DESIGN_v2_2026-11-29.md`, `docs/plans/2026-11-29_방사능_변이_설계.md`)는 다시 하지 않았다. 이 문서는 **총 쪽 카드만** 다룬다. 코드·그림은 안 바꿨다.

표기: **[사실]** 출처에서 확인 / **[추정]** 출처 묶음이나 일반 상식에서 내린 판단 / **[제안]** 우리 게임 안.

## 0. 한눈에 보기

| 카드 [제안] | 한 단계 효과 (우리 숫자) | 현실 근거 | 단점 | 난이도 |
|---|---|---|---|---|
| ① 방아쇠 손질 | 쏘는 간격 -8% | 방아쇠 당김 짧고 가볍게 | 없음(작게) | 쉬움 (`RAPID_PACE` 재사용) |
| ② 손잡이 테이프 | 허리 사격 퍼짐 6.0→5.2 | 미끄럼 줄어 손 흔들림 감소 | 없음 | 쉬움 (`spread_hip`) |
| ③ 두 손 파지 | 조준 완성 0.35→0.28초 | 안정된 자세 빨리 잡음 | 없음 | 쉬움 (`aim_time`) |
| ④ 야광 가늠쇠 | 조준 퍼짐 2.25→1.8 | 어두운 곳 조준 정확 | 없음 | 쉬움 (`spread_aim`) |
| ⑤ 확장 탄창 | 탄창 7→10 (한 번만) | 긴 탄창 | 장전 +0.1초 | 쉬움 (`MAG`) |
| ⑥ 탄창 손질 | 장전 1.2→1.05초 | 탄창 꺼내기 연습·위치 | 없음 | 쉬움 (`RELOAD_CUT`) |
| ⑦ 자작 소음기 | 총소리 범위 400→260 | 소리를 줄이지만 없애진 못함 | 사거리 630→570 | 쉬움 (`noise`, `range`) |
| ⑧ 할로포인트 | 몸통 맞은 좀비 경직 +50% | 몸 안에서 퍼져 멈추는 힘↑ | 관통 못 함 | 보통 |
| ⑨ 완전피갑(FMJ) 관통 | 한 놈 더 꿰뚫음, 뒤 놈은 피해 절반 | 잘 안 퍼져 뚫고 나감 | ⑧과 같이 못 낌 | 쉬움 (`pierce` 재사용) |
| ⑩ 긴 총열 | 사거리 +10%, 퍼짐 -10% | 총열 길면 탄속·안정 조금↑ | 조준 완성 +0.05초 | 쉬움 |

**원칙 [제안]:** 한 장이 바꾸는 것은 **숫자 하나, 10~25%**. 몸통 4발·머리 1발은 총 카드로 안 바꾼다(그걸 바꾸는 건 지금처럼 대가 붙은 「피의 대가」만).

### 사용자가 고를 것

1. **단계 방식** — A "같은 카드 또 뽑으면 한 단계 더(최대 3)" / **B "부위마다 하나 끼우기(총구·탄창·조준·탄), 다시 뽑으면 손질 +1(최대 2)" ← 추천** / C "부품 모아 작업대에서".
2. **단점 붙은 카드 비율** — 10장 중 3장(⑤⑦⑩, 추천) / 단점 없이 전부 작게 / 단점 카드 더 많이.
3. **탄 종류(⑧⑨)** — 둘 중 하나만 끼우는 선택으로 넣기(추천) / 관통탄 하나만 남기기.

## 1. 게임 조사

### 1.1 The Last of Us Part II — 작업대, 부품, 단계
- [사실] 작업대(25곳)에서만 주운 부품을 쓴다. 권총 업그레이드는 연사·안정성·반동·탄창 4가지, 부품 40·50·30·50, 합 170. 무기 12종에 업그레이드 35개. 출처: [PowerPyx](https://www.powerpyx.com/the-last-of-us-2-all-weapon-upgrades/), [GameSpot 작업대](https://gamespot.com/articles/the-last-of-us-part-2-workbench-locations-where-to/1100-6478615/), [Game8](https://game8.co/games/Last-of-Us-2/archives/290500)
- [사실] 조준경은 80부품이고, 그 무기를 가진 뒤에만 열린다. 엘리와 애비는 부품을 따로 모은다. 출처: [Game8](https://game8.co/games/Last-of-Us-2/archives/290500)
- [추정] 현실감이 나는 이유는 **한 무기에 몇 단계뿐이고 단계마다 바뀌는 게 "안정·반동·탄창"처럼 손에 쥔 느낌**이기 때문이다. 화력이 갑자기 두 배가 되지 않는다. 손으로 나사 돌리는 짧은 장면과 총 모양 변화가 "내가 손봤다"는 느낌을 준다.

### 1.2 Resident Evil 4 리메이크 — 상인 튜닝
- [사실] 위력·연사·장전·탄창 4가지를 각각 5단계까지 올리고, 다 올리면 전용 강화 하나가 열린다(예: 위력 2배). 한 무기 끝까지 약 40만 페세타. 예: Striker 위력 9→16.2, 탄창 12→24. 출처: [Gamepressure](https://www.gamepressure.com/resident-evil-4-1/upgrading-weapons/z710a05), [Stevivor](https://stevivor.com/guides/resident-evil-4-weapons-guide-all-weapon-and-upgrade-costs)
- [추정] 단계당 폭은 15~20%로 작지만, 끝 단계와 전용 강화는 "다른 총"이 된다. 우리 경고 사례로 본다: **마지막 단계에서 2배로 뛰는 것은 피한다.**

### 1.3 Escape from Tarkov — 부품마다 장단점
- [사실] 부품마다 반동·에르고(다루기)·정확도·탄속·내구 수치가 있다. 소음기는 소리를 줄이지만 탄속을 낮추고, 요즘 판에서는 에르고 손해가 크다. 반동 % 값은 곱해진다. 출처: [Tarkov 위키 Weapon mods](https://escapefromtarkov.fandom.com/wiki/Weapon_mods), [Performance modifiers](https://escapefromtarkov.fandom.com/wiki/Performance_modifiers), [TarkovForge](https://tarkovforge.com/attachments), [Guided.news](https://guided.news/en/guides/escape-from-tarkov-the-best-hk416-build-meta/)
- [추정] 현실감의 뿌리는 **"좋은 것엔 값이 있다"**는 점이다. 우리에겐 부품 2천 개는 무리이고, 단점 한 줄만 빌린다(⑦ 소음기 → 사거리 조금 손해).

### 1.4 그 밖 (자료 확인 안 함, 일반 평판) [추정]
- Metro: 같은 총의 부품을 그 자리에서 바꿔 끼운다. 부위마다 하나씩 끼운다는 점이 우리 B안과 같다.
- S.T.A.L.K.E.R. / DayZ / Project Zomboid: 총 상태·정비가 핵심이지만 고장 시스템이 새로 필요하다. 우리 규모에선 **넣지 않는다.**
- Hunt: Showdown: 탄 종류마다 장단점이 있어서 "더 센 탄"이 아니라 "다른 탄"을 고른다. ⑧⑨ 근거.
- Receiver 2: 동작 하나하나를 손으로 한다. 우리는 장전 손맛 정도만 빌린다(설계 후보 ④와 이어짐).

## 2. 실제 총기 상식 (짧게)

| 부품 | 이점 | 단점 | 근거 |
|---|---|---|---|
| 소음기 | 총소리를 줄인다(없애진 못함) | 무게·길이, 탄과 궁합을 탄다 | [사실] 탄에 따라 효과·신뢰성이 다르다: [Guns & Ammo](https://www.gunsandammo.com/editorial/six-reasons-why-modern-defensive-ammo-is-better-than-ever/249103). [추정] "영화처럼 조용하지 않다"는 일반 상식 |
| 확장 탄창 | 장전 전에 더 많이 쏜다 | 무겁고 길어 다루기 불편, 급탄 불량 위험 | [추정] 일반 상식(이번 검색에서 출처 못 찾음) |
| 조준기(야광 가늠쇠·레이저) | 조준이 빠르고 정확하다 | 거의 없음 | [추정] |
| 손잡이·파지 | 반동 조절, 연사 시 덜 흔들린다 | 거의 없음 | [추정] |
| 긴 총열 | 탄속·사거리가 조금 오른다 | 무겁고 느리게 겨눈다 | [사실] 탄속이 오르면 탄이 덜 떨어지고 빨리 간다: [Tarkov 위키](https://escapefromtarkov.fandom.com/wiki/Performance_modifiers) |
| 방아쇠 손질 | 당김이 짧고 가벼워 빨리, 덜 흔들리며 쏜다 | 너무 가벼우면 오발 위험 | [추정] |
| 할로포인트 | 몸 안에서 퍼져 멈추게 하는 힘이 크고, 과관통이 적다 | 장애물은 못 뚫고, 옷이 막으면 안 퍼진다 | [사실] [Pew Pew Tactical](https://www.pewpewtactical.com/hollow-points-vs-full-metal-jacket-ammo/), [Safariland](https://inside.safariland.com/blog/hollow-points-why-they-expand-and-why-they-dont/), [US Concealed Carry](https://www.usconcealedcarry.com/blog/hollow-points-or-full-metal-jacket-for-concealed-carry/) |
| 완전피갑(FMJ)·철갑 | 장애물·관통에 강하다 | 맞힌 뒤 멈추는 힘이 약하고, 뒤까지 뚫고 나간다 | [사실] 위 같은 출처 |

## 3. 카드 자세히 [제안]

숫자는 지금 `src/weapons.py` pistol `shot`과 `src/growth.py` 값 기준이다. 체감되는 순간과 손맛도 함께 적었다.

1. **방아쇠 손질**: `RAPID_PACE` 1.0→0.92→0.85. 빨리 누를 때 총소리 간격이 조금 촘촘해진다. 기존 "연사 개조"(자동 사격 1단부터)보다 작게.
2. **손잡이 테이프**: `spread_hip` 6.0→5.2→4.6. 조준점 원이 눈에 띄게 줄어든다.
3. **두 손 파지**: `aim_time` 0.35→0.28→0.22. 우클릭하면 조준점이 빨리 모인다.
4. **야광 가늠쇠**: `spread_aim` 2.25→1.8. 조준점 가운데에 작은 초록 점(그림 없이 그리기로 가능). 기존 "레이저"와 같은 자리여서 둘 중 하나만 남긴다.
5. **확장 탄창**: `MAG` 7→10(2단 12). 장전 +0.1초. 탄 UI 칸이 늘어나는 게 바로 보인다. 지금 `MAG` 30까지 가는 것은 너무 크다.
6. **탄창 손질**: 장전 1.2→1.05→0.95초. 장전 소리 간격이 짧아진다.
7. **자작 소음기**: 총소리 `noise` 400→260, `noise_far` 800→520. `range` 630→570. 총소리를 낮은 음으로(소리 높낮이 조절만), 총구 불꽃을 작게. 좀비가 덜 몰려오는 게 체감된다. 총 그림에 작은 막대가 필요하면 GPT 요청서를 쓴다(선택).
8. **할로포인트**: 몸통 한 발의 경직 시간 ×1.5, 관통 0. 맞은 좀비가 더 크게 뒤로 밀리는 게 보인다. 발수는 그대로 4발.
9. **FMJ 관통**: 기존 `pierce`처럼 한 놈 더 뚫고, 뒤 놈은 피해 ½. ⑧과 함께 못 낀다(탄 칸 하나).
10. **긴 총열**: `range` +10%, 두 퍼짐 -10%, `aim_time` +0.05초.

전부 끝까지 올려도 [추정]: 연사 +15%, 퍼짐 -30%, 장전 -20%, 탄창 +70%. 몸통 4발·머리 1발은 그대로라서 "총이 다른 총"이 되지 않는다. 시험판 「마지막 한 발」「메아리 탄」은 "장전 리듬을 바꾸는 규칙 카드"로 따로 두면 잘 맞는다.

## 4. 단계 방식 2~3안

| 안 | 어떻게 | 체감 | 갑자기 세짐 | 추가 일 |
|---|---|---|---|---|
| A 같은 카드 반복 | 지금처럼 `max` 3 | 단계마다 작다 | 한 가지만 몰아 뽑으면 셈 | 없음 |
| **B 부위 칸 (추천)** | 총구·탄창·조준·탄·방아쇠 5칸, 한 칸에 하나. 같은 부품 다시 뽑으면 손질 +1(최대 2). 다른 부품을 뽑으면 바꿔 끼울지 묻는다 | 칸이 하나씩 채워져 "총을 만들어 간다"는 느낌 | 칸 수가 상한(5칸×2) | 보통: 카드 뽑기에 칸 규칙만, HUD에 칸 5개 |
| C 부품+작업대 | 좀비가 부품을 떨구고, 안전한 곳에서 개조 | TLOU처럼 가장 현실적 | 적음 | 어려움: 줍기·작업대·화면 새로. 6분 판에 무겁다 |

[추정] B를 추천하는 이유: Metro·TLOU처럼 **부위마다 하나**가 현실감을 주고, 칸이 끝나는 지점이 있어서 6분 동안 세지는 폭이 저절로 막힌다. "바꿔 끼우기"는 Tarkov식 장단점 선택이 된다.

## 5. 몸 쪽 카드와 나누기 [제안]

총 카드는 **총 자체의 숫자**(퍼짐·간격·장전·탄창·소리·탄)만 바꾸고, 부위 칸에 끼운다. 아드레날린·처형·피의 대가는 **사람(몸·기세·대가)** 쪽 "변이" 카드로 칸 없이 둔다. 그래서 레벨업 3장 가운데 최소 1장은 총 부품, 1장은 몸 카드가 나오게 섞는다. 「피의 대가」처럼 몸통 발수를 바꾸는 큰 힘은 몸 쪽에만 두고 꼭 단점을 붙인다. 이렇게 나누면 "총은 현실적으로 조금씩, 몸은 아포칼립스에서 버티는 변화"로 역할이 겹치지 않는다. 「마지막 한 발」「메아리 탄」은 총 동작 규칙이므로 총 쪽 규칙 카드(칸 없음, 1장씩)로 둔다.

## 6. 손맛

- 부품 카드를 고르면 기존 장전 "철컥" 소리를 재사용하고, 총을 0.3초 들어 보이는 짧은 연출을 넣는다(기존 조준 자세 재사용, 새 그림 없음).
- 바뀐 숫자가 바로 보이는 곳(조준점 크기, 탄 칸, 소리 크기 원)을 카드를 고른 직후 0.5초 반짝인다.
- 새 그림이 필요한 것은 소음기 막대 하나뿐이고, 그것도 선택이다.

## 출처
- https://www.powerpyx.com/the-last-of-us-2-all-weapon-upgrades/
- https://gamespot.com/articles/the-last-of-us-part-2-workbench-locations-where-to/1100-6478615/
- https://game8.co/games/Last-of-Us-2/archives/290500
- https://www.gamepressure.com/resident-evil-4-1/upgrading-weapons/z710a05
- https://stevivor.com/guides/resident-evil-4-weapons-guide-all-weapon-and-upgrade-costs
- https://escapefromtarkov.fandom.com/wiki/Weapon_mods
- https://escapefromtarkov.fandom.com/wiki/Performance_modifiers
- https://tarkovforge.com/attachments
- https://guided.news/en/guides/escape-from-tarkov-the-best-hk416-build-meta/
- https://www.pewpewtactical.com/hollow-points-vs-full-metal-jacket-ammo/
- https://inside.safariland.com/blog/hollow-points-why-they-expand-and-why-they-dont/
- https://www.usconcealedcarry.com/blog/hollow-points-or-full-metal-jacket-for-concealed-carry/
- https://www.gunsandammo.com/editorial/six-reasons-why-modern-defensive-ammo-is-better-than-ever/249103
