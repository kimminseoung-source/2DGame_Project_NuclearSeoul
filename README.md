# 부산까지

핵 재난 이후, 부산행 구조 헬기가 올 때까지 끝없는 벌판에서 **10분을 버티는** 2D 탑뷰 좀비 생존 게임(뱀파이어 서바이버즈류)입니다. (Python + pico2d, 대학 과제)

![게임 화면: 좀비 떼 속에서 드론·탄환 폭풍으로 버티는 주인공](docs/presentation/screenshot.png)

**exe로 바로 실행**: `부산까지_v1.zip`을 풀고 `부산까지.exe`를 실행합니다. 서명 없는 exe라 Windows 경고(SmartScreen)가 뜰 수 있습니다.

## 실행 (Windows)

1. [Python 3.12](https://www.python.org/downloads/)를 설치합니다. (설치 화면에서 "Add python.exe to PATH" 체크)
2. 저장소를 내려받아 압축을 풉니다.
3. **`게임시작.cmd`를 더블클릭**합니다. 처음 한 번은 필요한 것을 설치하느라 1~2분 걸립니다(인터넷 필요).

직접 실행하려면:

```powershell
python -m pip install -r requirements.txt
python src/main.py
```

## 조작

| 키 | 하는 일 |
| --- | --- |
| `WASD` | 이동 |
| 자동 사격 | 아무것도 안 눌러도 가까운 좀비를 알아서 쏨 |
| 마우스 왼쪽 누르기 | 직접 조준 사격 (자동보다 세고 빠름, 머리 = 치명타). 조준 중에는 걸음이 느려짐 |
| `Space` | 구르기 (잠깐 무적) |
| `R` | 장전 (탄은 무한, 탄창이 비면 저절로 장전) |
| `T` · `X` | 레벨업 카드 화면에서 다시 뽑기 · 건너뛰기 (`1` `2` `3`은 고르기) |
| 마우스 휠 · `+` `-` | 화면 확대·축소 (1.5배~3배 단계) |
| `V` | 화면 흔들림 켜기·끄기 |
| `F11` | 전체 화면 켜기·끄기 |
| `Esc` | 멈춤 (조작법 · 설정 · 처음으로 · 게임 끄기). 다른 창으로 가도 저절로 멈춤 |

소리 크기·화면 흔들림·전체 화면 설정은 다음에 켤 때도 남습니다.

게임 안에서도 시작 화면과 멈춤 화면의 **조작법**에서 볼 수 있습니다.

예전 골목 맵 버전은 환경 변수 `BUSAN_AREA=alley`로 실행할 수 있습니다.

## 친구에게 보내기 (Python 없이 실행)

1. `tools\build_exe.cmd`를 더블클릭합니다. (처음 한 번은 무료 도구 PyInstaller를 내려받습니다)
2. 만들어진 `dist\부산까지_v1.zip`을 친구에게 보냅니다.
3. 친구는 **압축을 풀고 `부산까지.exe`를 더블클릭**하면 됩니다. "Windows의 PC 보호" 창이 뜨면 **추가 정보 → 실행**을 누릅니다(개인이 만들어 서명이 없는 프로그램이라 뜨는 안내입니다).

## 하는 법

1. 총은 가까운 좀비를 **알아서** 쏩니다. 움직여서 둘러싸이지 않게 합니다.
   - **왼쪽 마우스를 누르고 직접 겨누면 훨씬 셉니다**(빨리 쏘고, 뒤까지 뚫고, 머리를 겨누면 치명타). 조준 중에는 조금 느려집니다.
2. 좀비를 쓰러뜨리면 파란 결정이 나옵니다. 모으면 레벨업, 카드 셋 중 하나를 고릅니다(`T` 다시 뽑기 2번, `X` 건너뛰고 체력 회복. `R`은 장전).
   - 총 부품·능력, 알아서 싸우는 보조 무기(**드론·자동 포탑·박격포 지원·투척 지뢰·섬광탄**), 두 재료를 모으면 열리는 **진화 5종**.
   - 공격 강화를 모으면 총이 **5단계**로 진화합니다: 권총 → 쌍권총 → 산탄총 → 관통 소총 → 폭발 소총(쏘는 방식과 총소리가 달라집니다).
3. 시간이 갈수록 새 좀비가 알림과 함께 나옵니다.

   | 좀비 | 하는 짓 | 대처 |
   |---|---|---|
   | 자폭(주황, 깜빡이는 폭탄) | 가까이 오면 터진다 | 멀리서 쏘면 주변 좀비가 같이 날아감 |
   | 돌진(파랑) | 빨간 줄로 겨눈 뒤 달려든다 | 줄 밖으로 비키기 |
   | 분열(보라) | 쓰러지면 셋으로 갈라진다 | 마무리까지 |
   | 장갑(회색, 방패) | 몸통은 잘 안 박힌다 | 머리 겨누기 |
   | 침 뱉는 놈 · 덩치 | 멀리서 뱉는다 · 느리고 질기다 | 먼저 처리 |
   | **엘리트(금색 고리)** | 크고 질기다 | 잡으면 결정 잔뜩 + 회복약 |

4. **10분**에 거대한 감염체가 나옵니다. 쓰러뜨리면 헬기를 타고 **탈출 성공**.

맵은 구역 5종으로 나뉘고, 버려진 차·바리케이드·나무(길을 막음), **보급 상자**, **붉은 폭발통**(쏘면 터짐), **초록 웅덩이**(밟으면 느려짐)가 있습니다.

## 출처

- 그림 (CC0, 저작자 표시 없이 사용 가능한 무료 그림):
  - [Kenney](https://kenney.nl) (CC0 1.0): Roguelike Modern City, RPG Urban Pack, UI Pack - Pixel Adventure. 팩을 잘라 색을 맞춘 것 → `assets/kenney/` (`assets/kenney/LICENSE.txt`, 변환 스크립트 `tools/map/kenney_import.py`)
  - [CazBee](https://caz-bee.itch.io/zombie)의 "Zombie", [CazBee](https://caz-bee.itch.io/simple-turret)의 "Simple Turret" (itch.io, CC0). 좀비·포탑 → `assets/cc0_monsters/`
  - [inmenus](https://inmenus.itch.io/dog)의 "Dog" (itch.io, CC0). 감염견 → `assets/cc0_monsters/`
  - 위 itch.io 그림은 팔레트·외곽선을 바꾸거나 좌우 반전·크기 조정을 했습니다 (`assets/cc0_monsters/LICENSE.txt`에 기록).
- 예전 골목·서울역 맵의 지도 데이터 © OpenStreetMap contributors (ODbL)
- 효과음·배경음 대부분(총소리, 명중, 폭탄, 장전, 연속 처치, 보스, 음악 층): 외부 파일 없이 `tools/sounds/`의 코드로 합성
- 바람·사이렌·좀비 목소리도 직접 합성 (비상업 조건이던 AI 환경음은 2026-12-11에 교체)
- 글꼴: [Galmuri](https://github.com/quiple/galmuri) (SIL Open Font License)
- 전체 목록: [docs/references/ASSETS.md](docs/references/ASSETS.md)
- 평가해 주실 분: [플레이 평가지](docs/EVALUATION_2026-12-10.md)
- 4차 발표: [지인 플레이 테스트 안내](docs/presentation/4차_지인테스트_안내.md)

<details>
<summary>개발용</summary>

환경 변수 `BUSAN_DEV=1`로 실행하면 F1~F8 개발 도구(히트박스, 무적·소환 설정창, 성능 표시)가 켜집니다. 점검은 `python tools/checks/run_all.py`.

</details>

## 기획 및 제출 자료


- [상세 기획서 PPTX (20장)](docs/planning/부산까지_상세기획서_v1.0.pptx)
- [개발 요구사항 원문](PRD.md)
- [1차 발표 PDF (9장)](docs/presentation/부산까지_기획2_1차발표.pdf)
- [개발 계획](PLAN.md)
- **[조사·참고 자료 목차 (카테고리별, 모든 조사 문서)](docs/RESEARCH_INDEX.md)**
- [개발일지(날짜별)](docs/DEVLOG.md)
- [작업 회고와 학습 기록](docs/DEVELOPMENT_RETROSPECTIVE.md)
- [제출 확인 목록](docs/presentation/SUBMISSION_CHECKLIST.md)
- [콘셉트 이미지 및 출처](docs/references/ASSETS.md)
- [외부 도구·맵 에디터·에셋 활용 방안](docs/research/EXTERNAL_TOOLS.md)
- [고품질 도트 캐릭터 제작 방식 조사](docs/research/CHARACTER_PIPELINE.md)
- [처음 기획과 지금의 차이](docs/planning/ORIGINAL_VS_CURRENT.md)

## 폴더

- `docs/planning/`: 상세 기획 PPTX와 편집용 내용 원본
- `docs/presentation/`: 발표 PDF와 제출 확인 목록
- `docs/references/`: 콘셉트 이미지·참고 근거
- `src/`: 게임 코드 (아래 코드 구조 참고)
- `assets/`: 게임 이미지·음원과 [도트 리소스 제작 가이드](assets/ART_GUIDE.md)

## 코드 구조

| 파일 | 역할 |
| --- | --- |
| `src/main.py` | 창을 열고 입력·갱신·그리기를 반복 |
| `src/screens.py` | 시작·조작법·멈춤·결과 화면 |
| `src/play.py`, `src/pistol_hero.py` | 한 판의 규칙, 총을 든 주인공 |
| `src/infected.py`, `src/spitter.py`, `src/zombie_spawn.py` | 피폭체와 등장 |
| `src/horde.py` | 벌판 생존 모드: 좀비 물결·종류·보스, 자동 사격 |
| `src/growth.py` | 결정·레벨업 카드 |
| `src/hud.py`, `src/pixel_ui.py` | 화면 표시 |

예전 시험판은 [src/legacy](src/legacy/README.md)에 있습니다.

## 개발 원칙

리소스는 프로젝트 기준 상대경로로 로딩합니다. 실제 기능 구현과 검증 단위로 커밋하며, 완성된 작업을 사후에 나누거나 빈 커밋으로 개발 기록을 만들지 않습니다. 기획 1 ‘도장깨기’는 이 프로젝트에 포함하지 않습니다.

## 현실과 가상의 구분

실제 대응 원칙을 일부 참고하지만, 부산 이동·적 행동·체력 수치는 가상 설정입니다. 실제 비상대응 지침을 대신하지 않습니다. 참고 링크는 PRD와 기획서 발표자 노트에 기록했습니다.
