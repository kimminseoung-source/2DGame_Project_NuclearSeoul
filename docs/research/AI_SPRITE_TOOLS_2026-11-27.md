# AI 게임 원화·스프라이트 오픈소스 추가 조사

확인일2026-11-27. 트렌딩 보조 도구 외에 캐릭터 일관성/포즈/동작/도트 변환/검수에 직접 관련된10개 후보를 신규 조사 또는 재검토했다. **공식 문서 확인 단계이며 설치·모델 다운로드·추론·그림 제작은 하지 않았다.** 아래 품질·속도·메모리 수치는 제작자 설명이며 우리 환경의 검증값이 아니다.

## 현재 기준

- 작업판 기준: AI 최종 외형,3D는 자세 참고,4방향(앞·뒤·옆3세트와 좌우 반전), 방향마다 머리 공유. 기준 얼굴/몸 변경 제안은 별도 사용자 확인 대상으로 취급한다.
- 실제 nvidia-smi 조회: NVIDIA GeForce RTX5060 Laptop GPU,8151MiB VRAM.8GB에서 특정 모델이 실행된다고 단정하지 않는다.
- 모델 자체/가중치/출력 이미지/유료 API의 조건을 구분한다. 설치는 사용자 확인 후에만 진행하고 이번 작업에서 결제·가입·API 호출은 없다.

## 후보 비교

| 후보 / 공식 자료 | 실제 역할·공개 범위 | 실행·비용·제한과 우리 판단 |
|---|---|---|
| [2dimg2motion](https://github.com/WU-HAOTIAN34/2dimg2motion) / [README](https://raw.githubusercontent.com/WU-HAOTIAN34/2dimg2motion/main/README.md), [SKILL](https://github.com/WU-HAOTIAN34/2dimg2motion/blob/main/SKILL.md) | MIT 제작 절차/스킬. 기준 이미지 분석, 정체성 잠금, 키포즈/중간 그림 생성과 시트 정리. 자체 생성 가중치는 아니다 | 기존 조사 후보를 재검토. image_gen을 사용하는 경로가 있어 현재 내장 도구와 연결할 여지가 있다. 스킬 설치와 실행은 아직 하지 않았다. 프롬프트 잠금은 실제 얼굴 픽셀 일치를 보장하지 않으므로 방향별 머리 공유 검수를 유지한다 |
| [Sprite Pose Agent](https://github.com/JimboPicton/sprite-pose-agent) / [README](https://raw.githubusercontent.com/JimboPicton/sprite-pose-agent/main/README.md) | 브라우저 포즈 편집/타이밍·피벗·메타데이터. ComfyUI 경로는 IP-Adapter Plus + OpenPose ControlNet. 포즈 설계 화면은 패키지 설치 없이 HTML로 열 수 있다고 설명 | 관절 길이/무릎 높이를 생성 전에 눈으로 고치는 방식 참고. 실제 생성에는 별도 ComfyUI·모델이 필요하며 기존 SD1.5 실패와 비교해야 한다. LICENSE 파일 확인에 실패해 재사용 허용 범위는 미확인; 코드 도입은 보류 |
| [SpriteForge](https://github.com/Ping13with14/spriteforge) / [README](https://raw.githubusercontent.com/Ping13with14/spriteforge/main/README.md), [LICENSE](https://raw.githubusercontent.com/Ping13with14/spriteforge/main/LICENSE) | MIT 후처리 파이프라인. 시간축 알파 안정화, 위치 정리, 아틀라스/엔진 출력. 생성기는 provider 인터페이스로 분리 | 무료 기본 데모는 MockProvider의 합성 시험 영상이다. 실제 AI 생성은 별도 로컬 서버/유료 제공자 등을 연결해야 한다. 투명 가장자리·프레임 위치 정리에 참고할 후보이며 무료 모델이 포함됐다고 해석하지 않는다. 프레임 위치 고정은 지지 발 접지와 별개 |
| [PixelOE](https://github.com/KohakuBlueleaf/PixelOE) / [README](https://raw.githubusercontent.com/KohakuBlueleaf/PixelOE/main/README.md), [LICENSE](https://raw.githubusercontent.com/KohakuBlueleaf/PixelOE/main/LICENSE) | Apache-2.0 도트 변환 알고리즘. 윤곽 확장/대비를 사용하며 생성 AI가 아니다 | 기존 후보 재검토. 큰 원화를 작은 도트로 줄일 때 단순 축소와 비교할 가치가 있다. 잘못된 얼굴/관절을 고치지 않으며 얇은 손·총이 손실될 수 있다. 우리36px와 고정 팔레트/최종 머리 공유를 기준으로 별도 미리보기 시험 |
| [Sprute](https://github.com/sprited-ai/sprute) / [README](https://raw.githubusercontent.com/sprited-ai/sprute/main/README.md) | MIT 로컬 스프라이트 제작 CLI. 캐릭터 참고 그림, 방향 전환, 대기/걷기/달리기와 GLB 모션 안내. ComfyUI/모델을 설치하는 setup 제공 | 게임용 동작 생성이라는 목적은 직접 맞는다. 제작자는 RTX5090 32GB에서 시험했다고 명시하며, 이는 최소32GB라는 뜻은 아니다. 우리8GB 실행은 미확인. 기본 로컬 경로는 API가 필요 없다고 설명하지만 대체 워크플로에는 과금 API가 있고 모델별 조건도 별도다. 설치 전 사용 모델/다운로드량/경량화/라이선스 확인이 필요 |
| [Wan-Animate-2](https://github.com/Wan-Video/Wan-Animate-2) / [README](https://raw.githubusercontent.com/Wan-Video/Wan-Animate-2/main/README.md) | 캐릭터 이미지+동작 영상 입력. 추론 코드와 Base/Distillation 가중치 공개, 프로젝트 Apache-2.0 안내. 이전 Wan2.2-Animate와 별도 최신 후보 | 기존3D 보행 영상을 움직임 기준으로 주는 시험에 적합할 수 있다. 공식 기본 설정은720p에8×A800,480p에2×A800 시험이라고 명시. 우리8GB용 기본 실행안으로 추천하지 않는다. ComfyUI 공식 워크플로의 양자화 파일도 모델 본체15.51GB이므로 파일 크기와 실제VRAM을 구분하며 오프로딩/경량 경로 별도 확인 필요. 픽셀/알파/접지/루프 보장 모델은 아님 |
| [SpriteCast](https://github.com/Sunghwan0112/spritecast) / [README](https://raw.githubusercontent.com/Sunghwan0112/spritecast/main/README.md) | MIT Claude Code 플러그인.3D로 게임 시점·동작·그림자를 안내하고 이미지 모델로 스타일을 입히는 구조. 방향/동작·소품 예제 공개 | 사용자 제안인3D 자세 참고+AI 최종 그림과 구조가 가장 가깝다. 그러나 실제 그림 생성에는 OpenAI 키,3D 생성에는 Tripo 키 등 과금 경로가 있다. 무료 체험과 무료 전체 제작은 구분한다. 이번 무료 도구 기준에서는 유료 경로를 쓰지 않고 기존 Blender 가이드와 비교할 설계 참고로 보류. 100px급 예시가 우리36px에서 같은 품질을 뜻하지 않음 |
| [AI Sprite Animation](https://github.com/JatCool/AI-Sprite-Animation) / [README](https://raw.githubusercontent.com/JatCool/AI-Sprite-Animation/main/README.md) | MIT Unity 패키지. 원본 픽셀을 뼈대로 움직이는 Rig, AI Pose+Rig, AI Redraw 세 경로. 모델은 별도 라이선스/다운로드 | 기본 Rig는 얼굴/팔레트를 보존하지만 우리가 실패한36px 파츠 회전 문제와 비교해야 한다. Unity6000.6/Windows11/측면 인체 기준이며 pico2d에 바로 설치하는 패키지가 아니다. AI Redraw는 제작자 RTX3080 10GB에서 약7GB VRAM 시험이나 우리8GB 성공 근거는 아님. 몸 비율/접지/정체성 평가 방식 참고 우선 |
| [RD Flow64](https://github.com/Retro-Diffusion/rd-flow-64) / [README](https://raw.githubusercontent.com/Retro-Diffusion/rd-flow-64/main/README.md), [모델 라이선스](https://raw.githubusercontent.com/Retro-Diffusion/rd-flow-64/main/MODEL_LICENSE.md) | 네이티브64×64 RGBA 정지 이미지 생성. 코드MIT, 가중치 공개지만 모델은 비상업용 별도 라이선스. README는 출력 이미지의 상업 이용을 허용한다고 구분 | 도트 아이템·소품의 정지 이미지 시험 후보. 연속 동작/참조 포즈 생성용으로 확인하지 않았다. 그리기 모델542MB 외에 프롬프트 인코더6.2GB, 전체 다운로드 약6.8GB. 제작자는 인코더CPU/그리기GPU 분리로 낮은VRAM 사용을 설명하나 우리 기기 실측은 없다. 모델의 상업적 사용·출력 재학습 금지 등 조건을 코드MIT와 혼동하지 않는다 |
| [Pixelorama](https://github.com/Orama-Interactive/Pixelorama) | 공개 픽셀 아트·애니메이션 편집기, Windows/Linux/macOS/Web 안내 | 생성 AI가 아니라 최종 프레임/레이어/동작을 확인하는 편집기 후보. 참고 도구이며 이번에 설치/실행하지 않았다. 프로젝트 내 .pxo 자료가 있다는 사실만으로 이번 사용을 주장하지 않는다 |

## 추가 연구 자료와 보류 사유

- [Neural Controlled Directional Frame Generation for Sprite Animation](https://arxiv.org/abs/2610.27253): 기존 두 프레임에서 중간/이전/다음 프레임을 추정하는 연구. 이번 확인에서 바로 쓸 공식 코드·가중치 배포를 검증하지 못해 실행 후보와 분리한다. 논문 수치를 실제 걷기 자연스러움 검증으로 쓰지 않는다.
- [ComfyUI 공식 Wan-Animate-2 워크플로](https://github.com/Comfy-Org/workflow_templates/blob/main/templates/video_wan_animate2_distilled.json): 모델 링크/규모 확인 자료다. 양자화된 모델 파일이 존재하는 것만으로8GB에서 원활하게 실행된다고 하지 않는다.
- GitHub 라이선스 메타데이터 API 조회는 실패했다. README 및 직접 열린 LICENSE/MODEL_LICENSE를 근거로 구분했으며 Sprite Pose Agent의 LICENSE는 미확인으로 남겼다. 라이선스가 미확인인 코드는 재사용하기 전에 확인한다.

## 권장 시험 순서 — 제안, 미실행

1. 기준 이미지/목·머리/의상/4방향 규격을 작업판의 사용자 결정과 맞춘다. 기준 변경이 확인되지 않은 상태에서 새 캐릭터를 확정하지 않는다.
2. 기존 이미지 생성 도구에2dimg2motion의 정체성 잠금/키포즈/팔다리 연결 검수 절차를 대조한다. 설치 여부는 사용자 확인 후 결정한다. Sprite Pose Agent는 포즈 편집 방법 참고로 제한한다.
3. 같은 큰 원화 하나를 단순 축소와PixelOE로 비교한다. 원래 그림과36px 결과를 구분하며 얼굴/머리 크기, 손·총·외곽선 보존을 평가한다. 캐릭터를 새로 생성한 시험과 혼합하지 않는다.
4. 새 동작 생성 모델 중 Sprute의 정확한 모델 목록/라이선스/8GB 가능 경로를 먼저 확인한다. Wan-Animate-2는 요구 자원이 큰 별도 장기 후보로 남긴다. SpriteCast의 유료 경로는 진행하지 않는다.
5. 생성 시험을 한다면 동일한 옆모습/걷기 한 주기로 기존 방식과 비교한다. 원본 생성 결과와 머리 공유·후처리 후의 결과를 따로 평가한다. 강제 머리 합성으로 원본 생성기의 일관성 점수를 높여 보고하지 않는다.
6. 평가 항목: 얼굴·머리 크기/의상/체형, 실제 좌우 발 교대, 접지/보폭·속도, 손·총 기준, 투명 가장자리, 루프 첫·끝, 수정 시간/실행 자원. 같은 시드/프롬프트가 얼굴 일치 보장이라는 주장은 하지 않는다. 그림 제작 후에는 프로젝트 규칙의 GPT 자체 검수→Claude 재확인을 따른다.

## 이번 완료 범위

공식 저장소/문서 비교와GPU 조회, 후보별 공개 범위·비용·제한·시험 우선순위 기록까지 완료. 게임/자산 변경·설치·모델 다운로드·추론·성능 검증은 없음. 다음 작업은 새 대화에서 이 문서와 작업판을 읽고 시험 하나를 선택하는 것이다.

## 관리자 재검토 — 현재 프로젝트에서 우선 시험할 제작 방법 (2026-11-27)

상태: **제안·문서 조사 완료, 품질 비교 미실행**. 사용자 요청으로 기존 조사와 실패 기록을 대조하고 공식 README·소스·모델 배포 목록을 다시 확인했다. 아래는 무료 도구, 얼굴 일관성, 작은 도트, 현재 PC를 고려한 우선순위다. 실측으로 모든 후보 중 최적이라고 입증한 결과는 아니다.

### 기존 기록과 실제 문제

- 조사 기록은 이미 있다: 이 문서의 10개 후보, `../references/USEFUL_TOOLS.md`, `../../assets/characters/ART_FEEDBACK.md`. 도구 목록을 새로 늘리는 것보다 실패 원인에 맞는 적용이 필요하다.
- 사용자 기준은 칼 정지 그림, 64×64 칸에 인물 약37px, 4방향이다. 큰 원화가 보기 좋아도 이 크기에서 얼굴·손·무기가 읽히지 않으면 실패다. 아트 바이블 4-1의 주인공 기준을 우선한다.
- 기존 실패: 다른 원화의 얼굴 혼합, 좌우 다리가 반복되는 생성, 과한 무릎 들기, 작은 파츠 회전으로 보행 대체, 프레임 위치 정렬을 발 접지 완료로 해석. 머리 픽셀 일치만으로 동작 품질을 판정하지 않는다.
- GPU 재조회: RTX5060 Laptop,8151MiB. 이번에도 후보 설치·모델 다운로드·추론은 하지 않았다. 작업판의 PixelOE 설치 확인 대기는 그대로 유지한다.

### 도구별 채택 판단

| 도구 | 공식 자료에서 재확인한 범위 | 현재 채택 판단 |
|---|---|---|
| [2dimg2motion](https://github.com/WU-HAOTIAN34/2dimg2motion) | MIT 제작 스킬. 기준 분석→정체성 고정→주요 자세 재작화→중간 프레임→정리/검수. 자체 그림 생성 모델이 아니다 | **제작 절차 참고 1순위**. 기준 외형·팔다리 연결·무기 위치를 명시한다. 프롬프트만으로 머리 픽셀이 같아진다고 보지 않는다. 스킬 설치와 전체 자동 실행은 미검증이며, 그림 생성 도구의 사용량·비용은 별도다 |
| [PixelOE](https://github.com/KohakuBlueleaf/PixelOE) | Apache-2.0. 윤곽 확장/대비 기반 축소, 신경망 없는 처리, CPU 경로. README는 기존 CLI를 legacy라고 표시 | **큰 원화 축소 비교 1순위**. 배경·소품에도 후보. 이미37px인 완성 도트에 재적용하는 것을 기본으로 하지 않는다. 실제 설치 버전의 API를 확인하며 GPU 설치를 필수로 만들지 않는다 |
| [Pixel Snapper](https://github.com/Hugo-Dz/spritefusion-pixel-snapper) | MIT. 불규칙한 도트를 격자에 정렬. CLI에 픽셀 크기 지정, 사용자 팔레트, 폴더 일괄 처리 제공 | **불규칙한 AI 도트 입력일 때 대안**. 연속 동작은 같은 격자 설정·팔레트를 사용해 비교한다. PixelOE 다음에 무조건 적용하지 않는다. 얇은 손/총 손실과 프레임 깜빡임은 별도 검수 |
| [Pixelorama](https://github.com/Orama-Interactive/Pixelorama) | MIT. 레이어·프레임·어니언 스킨·팔레트·타일맵·PNG/시트 출력. 공식 GitHub Releases 배포 경로 | **최종 편집·비교 도구 1순위**. 앞뒤 프레임을 겹쳐 발/목/손을 고치고 얼굴 레이어를 관리한다. 유료 판매처 구매를 전제로 하지 않는다. 이번 설치/실행 여부는 확인하지 않았다 |
| [Sprute](https://github.com/sprited-ai/sprute) | 로컬 동작 생성. [models.py](https://github.com/sprited-ai/sprute/blob/main/src/sprute/models.py)에 FLUX.1-Fill-dev, AniSora HIGH/LOW, SCAIL-2 FP8, 배경 제거, Kimodo 등 명시. [setup.py](https://github.com/sprited-ai/sprute/blob/main/src/sprute/setup.py)는 기본 MODELS 전체를 다운로드 계획에 넣음 | **지금 첫 설치 대상으로는 보류**. SCAIL-2 해당 파일만 [17.7GB](https://huggingface.co/Comfy-Org/SCAIL-2/tree/main/diffusion_models). 이는 파일 크기이지 필요 VRAM이 아니다. 8GB 오프로딩 실행/속도 미검증. 필요 단계만 분리할 방법과 모델 조건부터 확인해야 함 |
| [RD Flow64](https://github.com/Retro-Diffusion/rd-flow-64) | 정지64×64 RGBA 모델. 제작자는 CPU 인코더/GPU 그림 분리와 총 약6.8GB 다운로드 안내 | **소품 정지 그림의 후속 시험 후보**. 현재 주인공의 동일 얼굴/동작 생성 대체로 선택하지 않는다. 코드와 달리 [모델은 비상업용 별도 조건](https://github.com/Retro-Diffusion/rd-flow-64/blob/main/MODEL_LICENSE.md), 출력 이용 조건도 별도. 우리 PC 실행은 미검증 |

Sprute의 MIT 표시는 연결된 모델 모두의 무제한 이용 허가가 아니다. 예를 들어 [FLUX.1-Fill-dev 모델 카드](https://huggingface.co/black-forest-labs/FLUX.1-Fill-dev)는 별도 비상업용 모델 조건과 접근 동의를 안내한다. SpriteCast는 기존 Blender 참고 구조를 읽는 데 활용하되 API 키가 필요한 제작 경로는 진행하지 않는다. Wan-Animate-2·Unity 전용 AI Sprite Animation은 기존 문서의 자원/엔진/시점 제약 때문에 후순위를 유지한다. Sprite Pose Agent LICENSE는 다시404여서 코드 재사용을 보류한다.

### 권장 제작 순서 — 먼저 옆모습 걷기 한 주기

1. **기준 고정**: 칼 정지 원본을 보존하고 머리 마스크·목·바닥·색 견본·손/무기 기준점을 기록한다. 같은 방향의 머리는 공유한다. 검/어깨가 섞인 직사각형 해시 대신 실제 머리 마스크를 비교한다.
2. **자세부터 확인**: 기존 Blender/3D를 자세 참고로만 사용한다. 좌발 접촉→통과→우발 접촉→통과의 주요4자세를 먼저 확인한다. 작은 다리 그림을 회전/늘이기만 해서 동작을 대체하지 않는다.
3. **그림 제작**: 2dimg2motion의 기준 잠금·주요 자세 재작화 절차를 참고한다.4자세에서 좌우 발이 읽힌 뒤 필요한 중간 그림을 보태8프레임 한 주기를 시험한다. 스킬의 기본 프레임 수를 게임 규격으로 강제하지 않는다. 생성 수단은 별도이며 추가 유료 API를 기본 경로로 잡지 않는다.
4. **입력에 맞는 변환 하나 선택**: 이미 깨끗한 작은 도트는 그대로 마무리한다. 큰 원화는 단순 축소와 PixelOE를 비교한다. 도트 격자만 불규칙하면 Pixel Snapper를 별도 비교한다. 격자가 다른 그림을 억지로 이어 붙이거나 변환기를 연속 적용해 세부를 지우지 않는다.
5. **최종 픽셀 편집**: 방향별 머리 공유, 목 연결, 팔레트, 손/무기·외곽선을 수정한다. 원본 생성 결과/변환 직후/최종 수정본을 구분해서 보관한다. 수정 전 얼굴 불일치를 후처리 뒤 점수로 숨기지 않는다.
6. **게임 검수**: 정지 루프와 실제 이동, 이동 사격, 방향 전환을 구분한다. 지지 발의 화면/월드 좌표는 캐릭터 이동과 함께 추적한다. 이후 GPT 자체 검수→기존 규칙의 Claude 재검증→사용자 판단 순서로 연결한다. 이번 조사는 해당 제작/검증을 실행하지 않았다.

배경은 같은 카메라·빛·도트 크기의 작은 골목 한 조각부터 비교하고 타일 연결을 확인한다. PixelOE는 재질/윤곽 축소 후보, Pixelorama는 타일 연결·팔레트 수정 용도다. UI는 작은 글자·눈금·아이콘의 실제 화면 가독성을 먼저 검수하며 캐릭터 생성 모델 도입의 이유로 쓰지 않는다.

### 비교 시험과 채택 기준

- **시험을 분리**: PixelOE 단일 원화 시험은 도트 변환을 평가한다. 보행4→8자세 시험은 동작을 평가한다. 정지 그림이 좋아졌다고 걷기가 해결됐다고 보고하지 않는다. 진행 중인 PixelOE 시험을 중복 착수하지 않는다.
- **변환 비교**: 같은 큰 입력·크롭·인물 높이·64×64 칸·바닥을 유지한다. 단순 최근접 축소를 기본 비교본으로 두고 PixelOE, 필요할 때만 Pixel Snapper를 대조한다. 원본 해시와 설정을 남긴다. 변환별 원색 결과와 공통 팔레트 결과를 구분한다.
- **필수 통과**: 최종 같은 방향 머리 마스크100% 일치, 의도하지 않은 반투명·잘림0, 손/무기 소실·좌우 다리 중복0. 키/폭/명암은 기준과 차이를 수치로 기록한다. 자세상 필요한 키 변화까지0으로 강제하지 않는다.
- **동작 통과**: 좌우 접촉/통과를 프레임에 표시한다. 지지 발의 전체 접촉 구간에서 이동 오차 최대/평균을 같은 속도의 기존판과 비교한다. 부츠 중심 한 점·프레임 위치 정렬만으로 접지 통과라 하지 않는다. 무릎 과상승·첫끝 끊김·사격 중 다리 멈춤도 검사한다.
- **선택 기준**: 실제 크기와 확대에서 사용자 선호, 프레임 깜빡임, 수정 시간, 처리 시간·메모리·저장 공간을 함께 비교한다. 변환 도구가 단순 축소보다 낫지 않으면 채택하지 않는다. 새 모델은 기존 결과보다 나아진 증거가 있을 때 확장한다.
- **다음 첫 단계**: 새 작업 대화에서 기존 PixelOE 계획과 진행 상태를 확인한다. 설치가 승인되었다는 기록이 없으면 사용자 확인을 받고 격리 환경에서 정지1장 비교를 실행한다. 보행 제작은 별도 작업으로 시작한다.

공식 페이지 열기 실패: Sprite Pose Agent LICENSE(404), Pixelorama 상세 animation/tilemap 문서 경로, Sprute workflows 디렉터리 웹 열기. Pixelorama 기능은 공식 README로, Sprute 의존 모델/설치 범위는 공식 소스와 GitHub tree API로 교차 확인했다. 실패한 문서의 내용을 확인했다고 주장하지 않는다.
