# 완성 게임 점검표 (2026-12-10)

목표: 처음 켠 사람이 설명 없이 한 판(시작 → 목표 → 승리/패배 → 결과 → 다시)을 해 볼 수 있다.

## 출처 (무료 공개 자료)

- [QA checklist for indie releases — TechBloat](https://www.techbloat.com/indie-game-qa-checklist-what-to-test-before-release.html): 모든 승리·패배·일시정지·재시작 길을 실제로 밟아 본다.
- [Web game QA checklist — Abratabia](https://abratabia.com/game-testing/qa-checklist.php): 재시작은 상태를 완전히 초기화, 결과 화면에서 처음으로 갈 수 있어야 함, 소리 설정 확인.
- [Review checklist — Screwloose Games](https://screwloose-games.github.io/documentation/content/guides/game_design/review-checklist.html): 시작 화면, 시작·일시정지의 설정, 언제든 조작 설명 다시 보기.
- [Game Accessibility Guidelines (basic)](https://gameaccessibilityguidelines.com/basic/): 메뉴를 여러 번 거치지 않고 시작, 읽히는 글자 크기, 쉬운 말, 효과음·배경음 따로 조절, 설정 저장.
- [Playtest survey questions — Bugnet](https://bugnet.io/blog/playtest-survey-questions-for-your-game), [How to write a playtest survey — Wireframe](https://wireframe.raspberrypi.com/articles/how-to-write-a-playtest-survey): 평가지는 10분 안, 플레이 직후, "겪은 일"을 묻는다.

## 점검표와 판정 (고치기 전, 숨긴 창 실측)

| # | 항목 | 판정 | 근거 |
|---|---|---|---|
| 1 | 시작 화면 (시작·설정·나가기) | 됨 | `src/screens.py` title_boards, 화면 검수 "잘 읽힘" |
| 2 | 첫 30초 조작·목표 안내 | 부분 | 키 안내 30초와 목표 쪽지는 있음. 이야기·승리 조건 설명 없음, 일시정지에서 조작법 다시 보기 없음 |
| 3 | 패배 → 결과 → 다시/처음으로 | 됨 | 가만히 두면 59초에 사망, 결과 4줄 + 버튼. "사망" 제목은 없음 |
| 4 | 승리 → 결과(엔딩) → 다시/처음으로 | **없음** | 기차 도착 뒤 작은 회색 상자 "다음 구역은 아직 · R 다시"뿐. 버튼·처음으로 없음 |
| 5 | 플레이 중 실수로 판이 날아가지 않음 | **없음(치명)** | 안내는 "R 장전"인데 R을 누르면 판 전체 초기화 (시계 2.0→0.0, 처치 7→0) |
| 6 | 일시정지·소리 크기·나가기 | 부분 | Esc 일시정지, 전체/효과음/배경음 있음. 일시정지에서 바로 끄기 없음, 설정 저장 안 됨 |
| 7 | 난이도 곡선(처음 5분) | 미확인 | 가만히 있으면 59초 사망, 60초에 좀비 44마리. 사람이 해 본 기록 필요 |
| 8 | 멈춤·치명 버그 없음 | 부분 | 5분 넘게 자동 실행 오류 0. 점검 106개 중 105 통과(12-02, 시험용 그림 점검 1개 실패) |
| 9 | 성능 | 됨(이 컴퓨터) | 숨긴 창 좀비 44마리 68fps, 52마리 62fps |
| 10 | 손맛·UI 가독성 | 부분 | 효과·소리 있음. 밤 화면이 어두워 좀비·주인공 구분 어려움, 일부 칸 글자 뜻 불명 |
| 11 | 누구나 실행 | 부분 | `python src/main.py`만 있음. 더블클릭 실행 파일 없음 |
| 12 | README가 지금 게임과 맞음 | **없음** | 칼 근접전 위주의 옛 설명. 총·레벨업 설명 없음 |
| 13 | 크레딧·출처/라이선스 | 부분 | 문서에는 있음(`docs/references/ASSETS.md`), 게임 안에는 지도 출처 한 줄뿐 |
| 14 | 개발 단축키 숨김 | **없음** | F1~F8이 켜져 있음. F4 무적·소환, F2는 판 초기화 |
| 15 | 시험 스위치 기본 꺼짐 | 됨 | 시연 모드는 `BUSAN_DEMO=1`일 때만 |

고친 뒤 판정: [검증 평가 문서](../EVALUATION_2026-12-10.md) 2장 (b).
