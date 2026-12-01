# AI 게임 제작 도움 리소스·GitHub 조사 (2026-11-14)

> **지속 관리 파일 · 최근 확인 2026-11-27.** GitHub에서도 직접 후보를 조사해 이 파일에 누적한다. 아래11-14 본문은 당시 기록이며, 현재 제작 판단은 파일 끝의 최신 갱신과 연결된 상세 조사를 따른다. 옛8방향/3D 최종 외형 추천과 실행 가능성 추정을 현재 확정으로 쓰지 않는다.

사용자 지시: "AI 게임 생성 도움 리소스, 깃허브도 조사해 봐." 조건: **무료만**(유료 API가 필요한 것은 표시). 받거나 설치하기 전에는 파일마다 허락.
이 컴퓨터: NVIDIA RTX 5060 노트북 GPU(8GB급), 메모리 31GB → 로컬 AI 모델을 돌릴 수 있는 사양.
라이선스·별 수는 검색 결과 기준이라 쓰기 전에 각 저장소에서 다시 확인한다.

## 1. 우리 프로젝트에 바로 쓸 만한 것 (추천 순)

| # | 이름 | 무엇 | 우리에게 | 비용·주의 |
|---|---|---|---|---|
| 1 | [BlenderMCP (ahujasid)](https://cdn.jsdelivr.net/gh/ahujasid/blender-mcp@main/README.md) | Claude가 Blender를 직접 조작(장면 만들기, 물체 배치, 화면 캡처). Poly Haven(CC0 텍스처·모델·HDRI)을 키 없이 불러옴 | 탑뷰 **배경(거리·건물·폐차) 장면을 Claude가 직접 만들고 렌더**, 주인공 8방향 렌더 카메라 조정. 지금 Blender 렌더 도구와 같은 흐름 | 무료. Claude Code 설정에 MCP 추가 필요(`claude mcp add blender uvx blender-mcp`), uv 설치 필요. 3D 생성 기능(Hyper3D, Hunyuan3D)은 별도 |
| 2 | [jsfxr](https://sfxr.me) / [rFXGen](https://git.tdem.in/raysan5/rfxgen) | 레트로 효과음 생성기(sfxr 계열) | 베기·발소리·예고음 같은 **짧은 효과음을 바로** 만들기. 도트 게임과 잘 맞음 | 무료, GPU 불필요. jsfxr는 npm 라이브러리도 있어 코드로 생성 가능 |
| 3 | Stable Audio Open (Stability AI) | 글로 설명하면 효과음·환경음(최대 47초, 44.1kHz) 생성, 로컬 실행 | 폐허 바람 소리, 피폭체 신음 같은 **현실적인 환경음** | 로컬 무료, GPU 6~8GB 필요(우리 사양으로 가능). 상업 이용 조건은 확인 필요. [Claude Code용 패키지 soundbox](https://trendshift.io/repositories/323872)도 있음 |
| 4 | [pixel-unslop (salvimateus)](https://github.com/SubmitGame/awesome-ai-game-dev-tools), spritefusion-pixel-snapper (Hugo-Dz) | AI나 렌더로 만든 흐릿한 도트를 **진짜 픽셀 격자에 맞추고 색을 정리** | Blender 렌더 → 도트 변환 결과를 더 깔끔하게(ART_FEEDBACK "3D 명암이 뭉개짐" 문제) | 무료 오픈소스(라이선스 확인 필요) |

## 2. 도트·스프라이트 생성 (참고, 신중히)

| 이름 | 무엇 | 주의 |
|---|---|---|
| [Sprite Sage](https://github.com/keystoneintelligence/spritesage) | AI로 스프라이트·애니메이션 생성·편집, GPLv3 | AI 기능은 외부 AI 제공자 설정 필요(유료일 수 있음). 편집·내보내기는 AI 없이 가능 |
| [PiXelDa](https://github.com/dada-x/pixelda) | AI 도트 에셋 생성 웹 플랫폼, MIT | 어떤 이미지 모델을 쓰는지 확인 필요 |
| Claude Code 스킬: [Agent Sprite Forge](https://openskillindex.com/skills/aradotso-trending-skills-agent-sprite-forge), [SpriteCook skills](https://github.com/SpriteCook/skills), [pixel-art-sprites (omer-metin)](https://claudemarketplaces.com/skills/omer-metin/skills-for-antigravity/pixel-art-sprites), [character-sprite (claude-office)](https://www.vibeindex.ai/skills/paulrobello/claude-office/character-sprite), [Pixel Art Animator (Aseprite MCP)](https://www.mdskills.ai/skills/pixel-art-animator) | 글로 도트 캐릭터·애니메이션 생성 | 상당수가 **유료 이미지 API**에 의존하거나 Aseprite(유료) 필요. 생성형 AI 그림은 동작마다 얼굴·옷이 달라지기 쉬워 ART_FEEDBACK 점검(일관성)에 걸림. 우리 3D → 도트 방식이 동작 일관성에서 유리 |

## 3. 모아 둔 목록 (계속 찾을 곳)
- [awesome-ai-game-dev-tools (SubmitGame)](https://github.com/SubmitGame/awesome-ai-game-dev-tools): 오픈소스 AI 게임 제작 도구, 매일 갱신
- [magictools (ellisonleao)](https://github.com/ellisonleao/magictools): 게임 제작 리소스 전반(Krita, LibreSprite 등 무료 도구 포함)
- GitHub 주제: [pixel-art-generator](https://github.com/topics/pixel-art-generator), [sprite-generator](https://github.com/topics/sprite-generator), [sprite-generation](https://github.com/topics/sprite-generation)
- Claude 게임 제작 스킬 모음: [skillselion game-dev](https://skillselion.com/game-dev)

## 4. 판단
- **가장 효과가 큰 것은 BlenderMCP.** 지금 막힌 "탑뷰 배경 그림"과 "8방향 주인공"을 Claude가 Blender에서 직접 만들 수 있다. 무료이고 지금 도구와 같은 방식(3D → 도트)이라 화풍이 이어진다.
- **효과음은 jsfxr로 시작**(바로, 가볍게), 환경음이 필요해지면 Stable Audio Open.
- AI 이미지 생성 스킬은 대부분 유료 API이거나 동작 일관성이 약해 **주인공에는 쓰지 않는 쪽**을 추천. 시안(한 장 그림) 정도에만.
- 기획 고정 문서 규칙 6(그림보다 재미 먼저)에 따라 그림 도구는 전투 재미를 확인한 뒤에 본격적으로.

## 출처
- [awesome-ai-game-dev-tools](https://github.com/SubmitGame/awesome-ai-game-dev-tools), [magictools](https://github.com/ellisonleao/magictools), [Sprite Sage](https://github.com/keystoneintelligence/spritesage), [PiXelDa](https://github.com/dada-x/pixelda)
- [BlenderMCP README](https://cdn.jsdelivr.net/gh/ahujasid/blender-mcp@main/README.md), [mcpservers: CSM blender-mcp](https://mcpservers.org/en/servers/CommonSenseMachines/blender-mcp)
- [Stable Audio Open 소개(The Decoder)](https://the-decoder.com/stable-audio-open-is-like-the-stable-diffusion-of-sound-design-and-its-completely-open-source/), [soundbox (Trendshift)](https://trendshift.io/repositories/323872)
- [sfxr.me (jsfxr)](https://sfxr.me), [rFXGen](https://git.tdem.in/raysan5/rfxgen)
- [SpriteCook skills](https://github.com/SpriteCook/skills), [skillselion game-dev](https://skillselion.com/game-dev)

## 2026-11-27 갱신 — GitHub 직접 조사와 지속 관리

- 사용자 재확인: GitHub에서도 따로 조사하고 파일로 유지한다. **이 파일을 지속 관리 목록**, [날짜별 상세 비교](AI_SPRITE_TOOLS_2026-11-27.md#관리자-재검토--현재-프로젝트에서-우선-시험할-제작-방법-2026-11-27)를 근거/시험 기준 기록으로 사용한다. 작업판에는 상태와 링크만 남긴다.
- 이번 GitHub 저장소 검색어: `pixel art animation sprites open source`(5개 반환). Pixelorama, spritesage, PixelHand, zakape, Loomlight가 검색됐다. PixelHand·spritesage의 공식 README를 추가 확인했다. 검색 결과에 있다는 이유로 나머지 후보의 기능/라이선스를 검증했다고 하지 않는다.
- 기존 조사와의 연결: [트렌딩 월간·주간·일간 조사](../references/USEFUL_TOOLS.md#2026-11-27--사용자-공유-github-월간주간일간-트렌딩), [직접 관련10개 도구 상세 비교](AI_SPRITE_TOOLS_2026-11-27.md). 이번 갱신에서 트렌딩 순위를 새로 조회한 것은 아니다.

| 저장소 | 확인 근거·상태 | 현재 판단 / 다음 확인 |
|---|---|---|
| [2dimg2motion](https://github.com/WU-HAOTIAN34/2dimg2motion) | 11-27 공식 README/LICENSE, MIT 제작 절차 | 기준 외형 고정·주요 자세·중간 그림·검수 참고 우선. 자체 생성 모델 아님. 설치/전체 실행 미검증 |
| [PixelOE](https://github.com/KohakuBlueleaf/PixelOE) | 11-27 공식 README/LICENSE, Apache-2.0 | 큰 원화→작은 도트 비교 우선. CPU 경로. 현재 별도 세션의 정지1장 시험은 설치 확인 대기라 중복 착수하지 않음 |
| [Pixel Snapper](https://github.com/Hugo-Dz/spritefusion-pixel-snapper) | 11-27 공식 README/LICENSE, MIT | 불규칙 도트의 격자·팔레트 정리 후보. PixelOE와 무조건 연속 적용하지 않음 |
| [Pixelorama](https://github.com/Orama-Interactive/Pixelorama) | 11-27 공식 README/LICENSE, MIT | 레이어·프레임·팔레트·타일 마무리 도구 우선. 현재 설치/실행 상태는 이번에 확인하지 않음 |
| [Sprute](https://github.com/sprited-ai/sprute) | 11-27 README·models.py·setup.py·SCAIL-2 배포 목록 | 기본 동작 모델 파일17.7GB, 여러 모델을 준비하는 구조. 파일 크기와 필요VRAM 구분. 우리8GB에서 실행/속도 미검증으로 첫 도입 보류 |
| [PixelHand](https://github.com/SirLichDevCraft/PixelHand) | 이번 추가 확인: [공식 README](https://github.com/SirLichDevCraft/PixelHand/blob/main/README.md)에 MIT·Node20.3+·MCP/CLI/JS·팔레트 인덱스·보호 영역·검수 출력 안내 | **검수/부분 픽셀 수정 구조 참고**. 캐릭터를 코드로 새로 그리는 주 제작 경로로 전환하지 않음. README는 예제를 수작업/반복 수정 결과로 구분하며 자동 모델 품질 검증은 미완료라고 명시. 설치/도입 미실행, 직접 LICENSE 대조는 미실행 |
| [Sprite Sage](https://github.com/keystoneintelligence/spritesage) | 이번 재확인: [공식 README](https://github.com/keystoneintelligence/spritesage/blob/main/README.md)에 GPLv3·프레임 편집·GLB 방향별 렌더·실험적 From Template 안내 | 기존3D 자세→그림 경로 참고. AI 없이 가져오기/편집/출력 가능하나 클라우드 생성은 별도 요금. 로컬 기본 모델/엔진은 대용량 별도 설치라 기본 도입 보류. 우리 pico2d 연결/8GB 실행 미검증 |

### 현재 우선 제작안과 갱신 규칙

- 최신 기준: 칼 정지 그림의 얼굴/도트,4방향,인물 약37px. 기존3D는 자세 참고이며 AI 최종 외형 방침을 유지한다.
- 우선안: 기준 얼굴 공유→기존3D로 좌우 접촉/통과4자세 확인→필요한 중간 그림→입력에 맞는 도트 변환 하나→픽셀/실제 이동 검수. 상세 비교 문서의 시험 기준을 따른다. 품질상 최적임을 실증한 상태는 아니다.
- 그림 작업 전 이 목록과 관련 상세 조사/실패 기록을 읽고, 부족한 후보만 GitHub에서 추가 검색한다. 직접 확인한 날짜·README/코드/모델 카드·라이선스·비용·환경·프로젝트 적합성·시험 결과를 함께 갱신한다.
- 상태를 `발견만 / 문서 확인 / 설치 / 실행 / 채택·보류·실패`로 구분한다. 검색 결과나 인기순을 실행 성공으로 취급하지 않는다. 실제 써본 결과와 실패 원인을 같은 항목에 되돌려 적는다.
- 향후 조사 시 이 파일을 누적 갱신한다. 날짜별 상세 파일은 비교 근거가 길 때만 추가하고 여기서 연결한다. 자동 정기 조사는 설정하지 않았다.
- 이번 변경: 문서 조사·목록 정리만. 설치·모델 다운로드·생성·게임 변경·커밋/푸시 없음.

### 11-27 실제 사용 결과 추가 — PixelOE

- 사용자 설치 승인 후 별도 `busan_ai/pixeloe_trial/.venv`에1.0.0/CPU torch 등 설치·의존성 검사·정지1장 처리 완료. [결과/비교 그림/주의점](../../assets/characters/previews/pixeloe_trial_v1/README.md). 코드 `tools/sprites/compare_pixeloe_idle.py`.
- 원본37px 칼 정지/최근접/PixelOE 강도1·2를 비교했다. PixelOE 호출 약0.10~0.11초, 원본 보존·구조 검사 통과. 공통 알파 복원/팔레트 보정은 PixelOE 자체 처리와 분리했다.
- 상태: **설치·실행 확인 / 자체 시각 판단상 주인공 자동 대체 채택 보류 / Claude 재검증 대기 / 게임 미연결**. 얼굴·재킷 세부가 달라져 사용자 기준 그림보다 낫다고 단정하지 않는다. 설치 성공을 그림 품질 통과로 쓰지 않는다.

### 11-28 실제 사용 결과 추가 Pixelorama

- 공식GitHub v1.2.4 Windows64 포터블 무료ZIP을 `busan_ai/tools/pixelorama-1.2.4/`에 설치·headless실행. 프로젝트공통머리/하체3레이어·칼/라이플2프레임의 `.pxo`를 제작하고 실제프로그램으로PNG내보내기 후 원래제작PNG와알파/보이는픽셀일치 검증.
- 결과: [공통캐릭터 프로젝트](../../assets/characters/previews/hero_unified_v1/README.md). 이경로는 오픈소스편집프로젝트/검수 활용이며 원화생성모델은내장AI다. GUI수작업편집이나로컬오픈모델생성을수행했다고하지않는다.
- 같은레이어로얼굴/체형기준을관리하는데실제로사용했으나, 자연스러움과사용자선호는 별도검수한다. 최신실행상태는 해당validation/README를확인.
