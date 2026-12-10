# 비슷한 인디게임 조사 — 우리 게임에 적용할 것만 (2026-12-10)

웹 검색 요약을 바탕으로 했다(원문 전부를 정독한 것은 아니다). "확인 못 함"은 검색에서 근거를 못 찾은 것.

## 적용 표

| # | 다른 게임이 한 것 | 근거 | 「부산까지」에 적용 |
|---|---|---|---|
| 1 | Vampire Survivors: 보상(레벨업)이 자주 온다(분석 글 기준 약 23초에 하나). 선택지 몇 개 중 하나만 고른다 | [Secret Sauce](https://jboger.substack.com/p/the-secret-sauce-of-vampire-survivors) | 첫 1분 안에 첫 카드, 이후 20~40초 간격이 되게 결정 양을 맞춘다 |
| 2 | VS: 처음은 약하게, 쉬운 구간과 몰려오는 구간이 번갈아 온다 | 위 글, [Epic](https://store.epicgames.com/news/vampire-survivors-built-genre-autoshooter-bullet-heaven) | 구간마다 "조용히 전진 → 몰려옴 → 구간 끝 버티기" 물결 |
| 3 | Brotato: 웨이브 길이가 20초 → 90초로 점점 늘고, 마지막에 보스. 다음에 올 것을 미리 보여 준다 | [Brotato Wiki](https://brotato.wiki.spellsandguns.com/Waves) | 첫 구간은 짧게(1분), 뒤로 갈수록 길게. 마지막 구간은 큰 버티기. 화면에 "다음: …까지 N m" |
| 4 | Death Road to Canada: 목적지까지의 여정 + 중간에 피할 수 없는 "농성(일정 시간 버티기)" | [PC Gamer](https://www.pcgamer.com/death-road-to-canada-game/), [Wikipedia](https://www.wikipedia.org/wiki/Death_Road_to_Canada) | 서울→부산 여정. 구간 끝마다 짧은 버티기(지금 서울역 방어 코드를 재사용) |
| 5 | Overland: 짧은 판이 끊겨 있기만 하면 "어디론가 가고 있다"는 느낌이 약하다는 평 | [PC Gamer 리뷰](https://www.pcgamer.com/uk/overland-review) | 맵을 이어진 한 길로. 위에 서울─●─부산 진행 막대와 남은 거리 항상 표시 |
| 6 | 픽셀 인디의 흔한 문제는 "못 그린 그림"이 아니라 "서로 안 맞는 그림". 팔레트 하나, 점 크기 하나, 외곽선 규칙 하나 | [스타일 가이드](https://www.sprite-ai.art/blog/2d-pixel-art-style-guide), [Lospec 외곽선](https://lospec.com/articles/pixel-art-outlines) | 주인공은 한 사람 한 외형. 외곽선·점 크기·키를 무기 3종에서 같게 |
| 7 | 어두운 배경에서는 밝은 가장자리(림 라이트)나 외곽선으로 인물을 떼어낸다. 흑백으로 봐서 구분되는지 확인 | 같은 검색 요약 | 주인공에게 밝은 테두리 + 발밑 빛 원(코드로 가능, 그림 새로 안 그려도 됨) |
| 8 | UI: 색 뜻을 고정(빨강=위험), 글꼴 둘 이하, 버튼·틀 한 종류를 모든 화면에서 재사용, 중요한 것은 크게 | [UI 일관성](https://indieklem.substack.com/p/7-how-to-keep-your-interface-consistent), [HUD 초보 실수](https://bootcamp.uxdesign.cc/7-obvious-beginner-mistakes-with-your-games-hud-from-a-ui-ux-art-director-d852e255184a) | HUD·카드·가방·멈춤·결과 화면이 같은 틀/글꼴/색을 쓰게 |
| 9 | 손맛: 작은 되먹임을 겹쳐 쌓는다(화면 흔들림은 짧게 사라지게, 멈칫, 소리) | Vlambeer "The Art of Screenshake" [정리](https://www.gameanalytics.com/blog/squeezing-more-juice-out-of-your-game-design) | 이미 있는 것 유지. 추가: 구간 도착 연출, 처치 누적 표시, 레벨업 순간 강조 |

## 확인 못 한 것

- 횡진행 + 뱀서류를 섞은 게임의 설계 자료: 못 찾음. 4·5번에서 빌려 온 판단이다.
- Brotato·20 Minutes Till Dawn의 타격감 세부 수치.

## 결론 [제안]

완전 열린 뱀서류로 바꾸기보다 **오른쪽으로 나아가는 길 + 뱀서류식 몰려오기·결정·카드**가 맞다. 이유: (1) "부산까지"라는 제목이 곧 목표가 된다, (2) 서울역 버티기·결정·카드 코드를 그대로 쓴다, (3) 지도는 글자 지도(`tools/map/text_area.py`)라 긴 길을 새로 만들기 쉽다.
