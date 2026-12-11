# 부산까지

핵 재난 이후, 부산행 구조 헬기가 올 때까지 끝없는 벌판에서 **10분을 버티는** 2D 탑뷰 좀비 생존 게임(뱀파이어 서바이버즈류)입니다. (Python + pico2d, 대학 과제)

## 실행 (Windows)

1. [Python 3.12](https://www.python.org/downloads/)를 설치합니다. (설치 화면에서 "Add python.exe to PATH" 체크)
2. 저장소를 내려받아 압축을 풉니다.
3. **`게임시작.cmd`를 더블클릭**합니다. 처음 한 번은 필요한 것을 설치하느라 1~2분 걸립니다(인터넷 필요).

직접 실행하려면:

```powershell
python -m pip install -r requirements.txt
python src/main.py
```

## 친구에게 보내기 (Python 없이 실행)

1. `tools\build_exe.cmd`를 더블클릭합니다. (처음 한 번은 무료 도구 PyInstaller를 내려받습니다)
2. 만들어진 `dist\부산까지_v1.zip`을 친구에게 보냅니다.
3. 친구는 **압축을 풀고 `부산까지.exe`를 더블클릭**하면 됩니다. "Windows의 PC 보호" 창이 뜨면 **추가 정보 → 실행**을 누릅니다(개인이 만들어 서명이 없는 프로그램이라 뜨는 안내입니다).

## 하는 법

1. 총은 가까운 좀비를 **알아서** 쏩니다(빨간 레이저가 겨누는 곳). 움직여서 둘러싸이지 않게 합니다.
   - **마우스를 눌러 직접 겨누면 훨씬 셉니다**(빨리 쏘고, 뒤까지 뚫고, 머리를 겨누면 치명타). 자동은 편하지만 약합니다.
   - 장전 중 막대의 흰 칸에서 **R**을 누르면 즉시 장전+강화.
2. 좀비를 쓰러뜨리면 파란 결정이 나옵니다. 모으면 레벨업, 카드 셋 중 하나를 고릅니다(클릭 또는 `1`·`2`·`3`).
3. 1분마다 한쪽에서 무리가 몰려오고(그쪽 화면 가장자리가 붉게), 시간이 갈수록 빠른 놈·덩치·침 뱉는 놈이 섞입니다. 강해질수록 좀비도 많아지고 단단해집니다. 두 가지 재료 강화를 2단계씩 모으면 **무기 진화**(탄환 폭풍·연쇄 폭발·전기 방벽)가 열립니다.
4. **10분**에 거대한 감염체가 나옵니다. 쓰러뜨리면 헬기를 타고 **탈출 성공**.

벌판에는 버려진 차·바리케이드·나무·잔해(길을 막음), **보급 상자**(부수면 결정·회복), **붉은 폭발통**(쏘면 주변 좀비가 날아감, 가까우면 나도 다침), **초록 웅덩이**(밟으면 느려짐)가 있습니다. 최고 기록은 결과 화면에 나옵니다.

## 조작

| 키 | 하는 일 |
| --- | --- |
| `WASD` | 이동 |
| 마우스 왼쪽 누르기 | 조준 사격 (세고 빠름, 머리 = 치명타) |
| `Space` | 구르기 (잠깐 무적) |
| `R` | 장전 (탄은 무한, 탄창이 비면 저절로 장전) |
| `E` | 탄 종류 바꾸기 |
| 마우스 휠 | 화면 확대·축소 |
| `V` | 화면 흔들림 켜기·끄기 |
| `F11` | 전체 화면 켜기·끄기 |
| `Esc` | 멈춤 (조작법 · 설정 · 처음으로 · 게임 끄기). 다른 창으로 가도 저절로 멈춤 |

소리 크기·화면 흔들림·전체 화면 설정은 다음에 켤 때도 남습니다.

게임 안에서도 시작 화면과 멈춤 화면의 **조작법**에서 볼 수 있습니다.

예전 골목 맵 버전은 환경 변수 `BUSAN_AREA=alley`로 실행할 수 있습니다.

## 출처

- 예전 골목·서울역 맵의 지도 데이터 © OpenStreetMap contributors (ODbL)
- 효과음·배경음 대부분(총소리, 명중, 폭탄, 장전, 연속 처치, 보스, 음악 층): 외부 파일 없이 `tools/sounds/`의 코드로 합성
- 바람·사이렌·좀비 목소리도 직접 합성 (비상업 조건이던 AI 환경음은 2026-12-11에 교체)
- 글꼴: [Galmuri](https://github.com/quiple/galmuri) (SIL Open Font License)
- 전체 목록: [docs/references/ASSETS.md](docs/references/ASSETS.md)
- 평가해 주실 분: [플레이 평가지](docs/EVALUATION_2026-12-10.md)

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
