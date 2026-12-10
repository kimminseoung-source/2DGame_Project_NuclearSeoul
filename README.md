# 부산까지

핵 재난 이후의 서울. 몰려오는 피폭체(좀비)를 뚫고 **지하철 입구**까지 가서, 부산행 기차가 올 때까지 버티는 2D 탑뷰 생존 슈팅 게임입니다. (Python + pico2d, 대학 과제)

## 실행 (Windows)

1. [Python 3.12](https://www.python.org/downloads/)를 설치합니다. (설치 화면에서 "Add python.exe to PATH" 체크)
2. 저장소를 내려받아 압축을 풉니다.
3. **`게임시작.cmd`를 더블클릭**합니다. 처음 한 번은 필요한 것을 설치하느라 1~2분 걸립니다(인터넷 필요).

직접 실행하려면:

```powershell
python -m pip install -r requirements.txt
python src/main.py
```

## 하는 법

1. 왼쪽 위 쪽지의 화살표를 따라 지하철 입구(초록 표지)로 갑니다.
2. 입구에서 `F`를 누르면 60초 버티기가 시작됩니다. 역의 군인·시민과 함께 버팁니다.
3. 기차가 오면 **탈출 성공**. 쓰러지면 **사망**, 처음부터 다시 합니다.

좀비를 쓰러뜨리면 초록 결정이 나옵니다. 모으면 레벨업하고, `1`·`2`·`3`으로 총 부품 카드를 고릅니다.

## 조작

| 키 | 하는 일 |
| --- | --- |
| `WASD` | 이동 |
| 마우스 왼쪽 | 쏘기 · 공격 |
| 마우스 오른쪽 | 정밀 조준 |
| `R` | 장전 (탄은 무한, 탄창이 비면 저절로 장전) |
| `Space` | 구르기 (잠깐 무적) |
| `Q` | 총 / 칼 바꾸기 |
| `F` | 줍기 · 기차 기다리기 |
| `E` | 탄 종류 바꾸기 |
| `1` | 붕대 감기 |
| `Tab` | 배낭 |
| 마우스 휠 | 화면 확대·축소 |
| `Esc` | 멈춤 (조작법 · 소리 설정 · 처음으로 · 게임 끄기) |

게임 안에서도 시작 화면과 멈춤 화면의 **조작법**에서 볼 수 있습니다.

## 출처

- 지도 데이터 © OpenStreetMap contributors (ODbL)
- 환경음 일부: [AudioLDM2](https://huggingface.co/cvssp/audioldm2) (CC BY-NC-SA 4.0, 비상업)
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
| `src/growth.py` | 결정·레벨업 카드 |
| `src/hud.py`, `src/pixel_ui.py` | 화면 표시 |

예전 시험판은 [src/legacy](src/legacy/README.md)에 있습니다.

## 개발 원칙

리소스는 프로젝트 기준 상대경로로 로딩합니다. 실제 기능 구현과 검증 단위로 커밋하며, 완성된 작업을 사후에 나누거나 빈 커밋으로 개발 기록을 만들지 않습니다. 기획 1 ‘도장깨기’는 이 프로젝트에 포함하지 않습니다.

## 현실과 가상의 구분

실제 대응 원칙을 일부 참고하지만, 부산 이동·적 행동·체력 수치는 가상 설정입니다. 실제 비상대응 지침을 대신하지 않습니다. 참고 링크는 PRD와 기획서 발표자 노트에 기록했습니다.
