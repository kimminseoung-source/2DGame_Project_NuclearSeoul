# 소리 다이나믹 조사·적용 (2026-12-01) [시험]

사용자: "소리적은 부분도 더 다이나믹하게 수정하는게 좋아보임". 토큰 절약 요청으로 조사는 1쪽.

## 지금 소리 (요약)
| 소리 | 언제 | 길이 | 문제(전) |
|---|---|---|---|
| shot | 권총 발사 | 0.45s, 22kHz | 1개뿐, 매 발 똑같음, 소음기는 같은 소리 작게 |
| slash_hit / head / infected_down | 명중·머리 처치·쓰러짐 | 0.07~0.35s | 1개씩, 반복 피로("기관총 효과") |
| reload / dry / hurt / ugh / pickup / step | 장전·빈 총·맞음·줍기·걸음 | 0.04~0.3s | 1개씩 |
| crystal_0..5 | 결정 연속 | 0.1s | 이미 음계로 올라감(좋음) |
| 좀비 groan·alert·warn·scream | 좀비 | 0.1~2s | 11-29에 겹침 상한·거리·팬 정리됨 |
| mus_* 6층 | 배경음 4단계 | 반복 | 단계 바뀔 때 신호 없음, 전투 층이 거리로만 쌓임 |

## 기법 (출처)
- **무작위 변화·버전 고르기**: 같은 소리 반복은 귀가 금방 알아챈다 → 음높이·크기 조금씩, 여러 버전 무작위, 바로 전 것 피하기. (Wwise/FMOD Random Container "avoid repeating last", GDC 2014 Kristoffer Larson "Audio Variation", Game Audio Implementation - Richard Stevens & Dave Raybould)
- **총소리 층**: 몸통(저음)·머리(트랜지언트)·꼬리(공간 울림)를 나눠 설계. 연속 사격에서 꼬리는 겹침 상한. (GDC 2016 "The Sound of Battlefield"/DICE 계열 발표, Charles Deenen "Next-gen weapon sounds")
- **덕킹·우선순위**: 중요한 순간 나머지를 내려 명료하게. (GDC 2011 Rob Bridgett "Mixing for games")
- **거리 감쇠·팬**: 11-29에 적용됨(유지).
- **정적의 대비·단계 신호**: 큰 전투 뒤 꼬리+정적, 단계 진입에 짧은 신호. (Winifred Phillips, "A Composer's Guide to Game Music", 수평/수직 재구성)

## 적용 (내려받기 없음)
- `tools/sounds/make_sfx.py`: 3층 총 `shot_0..3`(음높이 0.94~1.06, 잡음 씨앗 다름), 소음기 "퍽" `shot_sil_0..2`, 신호 `sting_tense/combat/end`.
- `tools/sounds/make_variants.py`: 명중·머리·쓰러짐·장전·빈 총·맞음·윽·줍기·걸음 등 15종 × 2버전(음높이 ±5~12%).
- `src/sound.py`: 같은 이름이면 버전 무작위(바로 전과 다르게), 크기 ±10%(총 ±8%), 총 무리 동시 3(꼬리 겹침 상한), 머리 처치 덕킹 추가. 소음기는 "shot" 0.35 요청을 `shot_sil`로 바꿔 냄(호출부 그대로).
- `src/music.py`: 긴장·전투·끝 진입 신호(같은 신호 4초 간격), 전투 2.5초 이어지면 저음 층 추가. 체력 낮을 때 먹먹함·정적은 기존 유지.
- 설정 소리 크기 3줄: 효과음은 `gain("sfx")`, 신호도 효과음 채널이라 같은 줄을 따름.

## 검수 (`tools/checks/check_sound_dynamics.py`, 소리 끔)
새 파일 40개 클리핑 0 · 버전 3~4개, 연속 같은 버전 0 · 크기 폭 14~19% · 0.8초 10발 → 6번만(동시 3) · 덕킹 0.59/1.00 · 거리 0/150/300 = 1.00/0.47/0.16 · 신호 tense→combat · 전투 1초 저음 0 → 4초 0.22.

## 남은 것
- **사용자 청취 판단 남음** (`tools/sounds/listen_dynamics.cmd` 직접 실행). 탄 종류·부품별 총소리 차이는 아직 소음기만.
- 체력 낮을 때 효과음 먹먹함(실시간 필터)은 SDL_mixer로 어려워 배경음만.
