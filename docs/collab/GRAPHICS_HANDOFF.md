# 그래픽 작업 인수인계 · Claude 시작 문서

최신 검수 결과: 제작·검수 분리 구성 끝남. 라이플 정지는 **최종 통과 없음**. 원래 칼 외형 유지, 목/개머리판과 발사손 수정이 다음 첫 단계. 공유 그림/보고서: assets/characters/previews/hero_original_rifle_redraw_v1/{diagnostic_comparison_v1_v2_4x.png,REVIEW_NATIVE.md}. A 얼굴 변화/B 머리 복원 후 목·총 연결 실패. 보행·사격 확장 및 게임 반영 보류.

정리일 2026-11-30. **현재 기준은 이 문서이며, 오래된 기록의 '최신/바꾸지 않는 기준/완료'가 아래 상태를 덮어쓰지 않는다.** 예전 원문은 [보관본](archive/GRAPHICS_HANDOFF_2026-11-30_before_consolidation.md)에 그대로 보존했다. src는 Claude의 동시 변경이 있으므로 작업 시작 때 실제 파일/git status를 재확인한다.

## 1. 1분 안에 이어받기

**현재최우선결정(이하이력보다우선): 사용자가 이전칼캐릭터를기준으로 칼/권총/라이플의얼굴·체형·의상을전부통일하라고확정했고,붕대제거유지/라이플우선완성을요청했다. 새96px다른캐릭터는최종기준으로미사용. 기존원래캐릭터라이플도어깨/팔이이상해재작화요청. 원래기준 `hero_unified_no_bandage_v1/sword_idle.png`, 새정지재작화작업 `hero_original_rifle_redraw_v1/`. 정지견착확인전보행/사격확장안함.**

사용자추가선택: 제작·검수하위세션+폴더분리. [운영문서](GRAPHICS_SESSION_WORKFLOW.md), 작업스냅샷 tmp/graphics_sessions/20261130_original_rifle_01/{inputs,production,review}. 제작rifle_production/검수rifle_review,root만프로젝트반영. 실제VM가아니고GPT검수이며Claude검수완료아님. 원화생성은built-in image_gen, 한차례도구거절후비전투정지요청으로재시도성공. 결과는정지후보검토중이지라이플전체완료아님.

**최신 플레이 연결:** 사용자 직접플레이 요청으로 `tools/run_rig_guided_rifle_trial.py` 작성/실행. 새96px 전용배율·피벗·총구·추정보폭으로기존게임에별도연결, 실제화면 RIG WALK V1·보행번호/새캐릭터 확인. 숨긴11장/좌우16키·사격중위상 PASS. **기본게임src교체완료/사용자자연스러움승인은아님.** Q/Tab시험판만잠금, 보행견착8키/정지3장 범위이며새전용반동/장전/피격사망미완료. [후보 README](../../assets/characters/previews/hero_rifle_rig_walk_v1/README.md) 최상단을읽을것.

**최신 실행결과: 정형화 기준을참고하라는 사용자요청으로 Blender5.2.3+로컬 Quaternius CC0 Walk_Loop의 실제관절32시점을 추출했다. `hero_rifle_rigguide_v1/`의 가이드로4번째를 왼발전진으로편집한 새후보 `hero_rifle_rig_walk_v1/` 작성. 다른보행7장은원본과픽셀일치. [4번째전후](../../assets/characters/previews/hero_rifle_rig_walk_v1/fourth_before_after.png), [전체8키](../../assets/characters/previews/hero_rifle_rig_walk_v1/sequence_review.png), [보행](../../assets/characters/previews/hero_rifle_rig_walk_v1/walk.gif), [README](../../assets/characters/previews/hero_rifle_rig_walk_v1/README.md). 사용자/Claude확인·실접지/게임연결은대기.** 캐릭터자체의3D리깅완성아님: 실제rig자료는자세기준, 최종도트수정은image_gen. 아래 '수정전' 기록은이전 hero_rifle_new_v1 원본의이력이다.

**최신 범위조정:** 사용자 "일단 한가지 무기를 가지고있는거부터 어떻게 퀄리티가 나오나 확인". 무기3종 정지비교/대량확장은 잠시 멈추고 주무기 라이플1종 품질을 먼저 확인한다. 새 외형 공통기준 방향은 유지하되 칼/권총 세트 확정은 아직 아니다. 현재방식은 동일참고를 사용한 built-in image_gen 자세편집→96px정리/공유얼굴마스크→시트/GIF검수이며 3D리깅/뼈대애니메이션이 아니다. 포즈별 AI 출력의 비율/무기/양발 오류를 검수로 잡아야 하며 자동 일관성을 보장하지 않는다.

**추가 피드백: 새보행4번째(0기준 walk_3)에서 왼발이 전진해야 하나 오른발이 반복 전진한다는 사용자지적. 현재 보행은 수정 필요/채택 보류. 먼저 양발을 표시해 전체8키를 재검수할 것. 이미지 수정은 아직 안 됐다. [전체 캐릭터 교체 순서](GRAPHICS_REPLACEMENT_PLAN.md) 참조.** 피드백 원본은 user_feedback_2026-11/new_rifle_fourth_pose_wrong_foot.png.

1. 루트 AGENTS.md, docs/COLLAB_BOARD.md, git status 확인. 타인 dirty 파일을 덮어쓰지 않는다.
2. 최신 후보의 [시연](../../assets/characters/previews/hero_rifle_new_v1/ready_walk.gif), [보행](../../assets/characters/previews/hero_rifle_new_v1/walk.gif), [전체 시트](../../assets/characters/previews/hero_rifle_new_v1/states_3x.png)를 실제로 본다.
3. [최신 후보 README](../../assets/characters/previews/hero_rifle_new_v1/README.md)와 validation.json 확인. 픽셀 검사와 사람의 동작 판단을 구분한다.
4. 첫 작업은 새11장의 어깨·양손·총·허리 연결/좌우 발 교대/시작·정지 연결 독립검수다. 사용자에게 한 주기씩 확인받고 확장한다.

새 Claude 대화에 붙일 지시문: [CLAUDE_GRAPHICS_START.md](CLAUDE_GRAPHICS_START.md). 전체 그림 위치: [자산 색인](GRAPHICS_ASSET_INDEX.md), [갤러리](GRAPHICS_GALLERY.html), 기계용 GRAPHICS_FILES.json.

## 2. 사용자 결정 · 지금 적용할 것

- 게임 「부산까지」. 주무기 **라이플 우선**, 칼은 후순위 보류. 그림에 권총이라고 쓰인 기존 게임 규칙을 라이플 전용 구현 완료라고 부르지 않는다.
- 원래는 칼 캐릭터 얼굴/옷/체형을 총과 통일, 맨팔(붕대 제거), 칼 위로 든 자세v3 선호였다.
- 11-30 실제플레이에서 상체/팔·총이 분리돼 보이고 견착이 부자연스럽다고 지적. 수동 도트 수정도 '엄청 이상함 다시해야할듯'으로 거절.
- 이후 외형 변경 허용. 새 시안이 다른 캐릭터라는 설명과 기존수정/새외형의 장단점을 들은 뒤 **'음 우선 저걸로해봐'**로 새 전신 외형의 짧은 시험 진행 승인. 이 승인으로 기존37px 얼굴/체형 고정 제약은 새 후보에 그대로 적용하지 않는다. **새 동작 최종승인/게임 일괄교체 승인은 아니다.**
- 자연스러움이 가장 중요. 팔·몸통을 따로 밀어 분리감을 만드는 방식, 전신 흔들기를 사격으로 대신하는 방식 반복 금지. 발사 중 다리 위상 지속, 손/총 연결, 강한 총 화면흔들림·몸루트 밀림 없음.
- 큰 자세/한 주기 단위로 확인받는다. 의도 불명확할 때 묻고, 사용자가 이미 정한 외형/우선순위는 반복 질문하지 않는다. 얼굴·옷·무기 일관성과 전체 연결을 실제 그림/플레이로 판정한다.
- 무료 도구만. 새 설치/비용 조건은 적용되는 사용자/AGENTS 지침 확인. 현재 작업에서 추가 설치/결제/커밋·푸시는 하지 않았다.

## 3. 지금 이어갈 최신 후보

`assets/characters/previews/hero_rifle_new_v1/` — **시험 진행 승인된 새 외형, 동작은 사용자/Claude 검수 대기**.

| 내용 | 파일 / 상태 |
|---|---|
| 외형 기준 | reference.png = 기존 shoulder_v1/raw_shoulder_reference.png 원본. 붉은 재킷/검은 머리/갈색 카고/맨팔/라이플, 이전 인물과 얼굴·체형 다름 |
| 정지3장 | low.png / raise.png / aim.png: 낮춰들기→견착중간→견착 |
| 보행8장 | walk_0.png…walk_7.png: 같은 전신 기반, 반대 발 반주기 수정. 예전 캐릭터 하체 합성 없음 |
| 시연 | ready_walk.gif / shoulder.gif / walk.gif / states_3x.png / preview.html |
| 편집/재현 | new_rifle_trial.pxo(96px/11프레임), tools/sprites/build_new_rifle_trial.py, raw 원화·prompts.json |
| 크기 | **96×96 RGBA, 기준 인물높이56px**, 바닥bbox81/82. 이전64×64/37px와 다름 |
| 자체검사 | 공유 새머리 마스크11장 일치, alpha0/255·테두리잘림0·입력SHA 보존. Pixelorama 실제 export11/11 픽셀 일치. 브라우저11장/반속보행·키단위·2배/3배 표시 확인 |
| 미확인 | 사용자 최신11장 동작 승인, Claude 독립검수, 발 접촉점/실보폭, 1px 바닥차이, 시작·정지 체중이동, 총길이/양팔 세부 일관성, 실제 게임연결 |

**사격반동/장전/칼/앞뒤방향/피격사망/줍기·교체 등 새 외형 세트는 미완료다.** 정지3장+보행8장을 전체 캐릭터 완성으로 세지 않는다.

## 4. 실패를 반복하지 말 것

| 시도 | 실제 판단 / 다음 작업 금지사항 |
|---|---|
| 칼 walk_v1 | 고정 상체와 다른 하체 수평합성 → 왼허리 패임·오른허리 턱. 종아리폭으로 골반/검 제거영역 결정한 것도 오류 |
| 칼 walk_v2 | 허리 재작업 대표1장만. 6장 보행 완성 아님. 라이플 우선으로 보류 |
| rifle_walk_v1 | 다리는 사용자 '많이 좋아졌어요'. 상체 한덩어리 bob은 뻣뻣함 지적 |
| rifle_walk_v2 | 몸통행별 shear/팔·총1키 지연 → 실제플레이 분리감. 최신 완성본으로 연결하지 않음 |
| rifle_shoulder_v2 | 56장 수동 도트 견착 수정, 실제 사용자 '엄청 이상함' 거절. 팔/몸/총 비율이 부자연스러움. run_rifle_shoulder_trial.py는 실패 시안 실행기 |
| 새 raw_walk_rejected | 두 반주기 모두 같은 밝은 다리가 앞섬. 반대 다리 구간 편집한 raw_walk.png로 교체 |
| 새 머리 사각마스크 | 총/조준기 일부가 낮춰든 자세 얼굴 옆에 남음. 턱 형태 마스크로 수정. 머리 공유 때 무기를 복사하지 말 것 |

숫자 PASS/렌더 성공/파일 개수/독립 정지시트 검사만으로 '자연스러움 완료'라고 보고했던 판단의 한계가 있었다. **사용자의 시각 거절이 검사 PASS보다 우선한다.**

## 5. 이전 칼·총 결과와 도구 조사

- 칼 원래기준 hero_redjacket_motion_v1/idle.png. 위쪽 칼 v1(전신변형)·v2(그립오류) 미채택, **v3 사용자선호**, v4는 더 선호되지 않음. 붕대 제거8px 수정본 hero_unified_no_bandage_v1. 칼 걷기/공격 전 세트 완료 아님.
- hero_unified_v1 / hero_unified_no_bandage_v1은 원래캐릭터 총·칼 정지 외형통일 시험. 새 캐릭터 승인으로 모든 옛 무기 그림이 자동 변경되는 것은 아님.
- hero_rifle_cycle_v1은 이전캐릭터 정지 들기/발사/복귀 시연. hero_rifle_walk_v1/v2는 이전 보행/이동사격 후보. 새 hero_rifle_new_v1에 이 팔·하체를 무조건 합성하지 않는다.
- 생성은 **built-in image_gen**, 오픈소스 이미지 생성모델을 사용했다고 말하지 않는다. 실제 원본/입력문은 후보별 raw/prompt.txt/prompts.json. 새 후보는 전신 원화 생성 후 Pillow/NumPy 정리와 새머리 마스크 공유.
- Pixelorama1.2.4 portable 실제 pxo import/export 검증에 사용. Pillow/NumPy가 정리/검수에 사용됨. PixelOE 설치/CPU 실행 비교는 했지만 개선 근거가 없어 주인공에는 **미채택**. 2dimg2motion 등은 절차/도구 조사이며 실제 생성모델 설치·사용과 구분한다.
- [지속 도구 조사](../research/AI_GAME_TOOLS.md), [오픈소스 추가조사](../research/AI_SPRITE_TOOLS_2026-11-27.md), [참고 도구](../references/USEFUL_TOOLS.md), [동작 규칙](../planning/MOTION_RULES.md), [피드백](../../assets/characters/ART_FEEDBACK.md). 오래된 추천/실행상태는 최신 후보 README와 실제 설치를 우선 확인.

개발 도구 위치(현재PC, 게임 리소스 절대경로로 쓰지 말 것):

- 이미지 정리 Python: `C:/Users/doboh/busan_ai/pixeloe_trial/.venv/Scripts/python.exe`
- Pixelorama: `C:/Users/doboh/busan_ai/tools/pixelorama-1.2.4/portable/Pixelorama-Windows-64bit/Pixelorama.exe`
- 게임 Python: 프로젝트 `.venv/Scripts/python.exe`. 다른PC에 환경 자체는 ZIP으로 배포하지 않는다.

## 6. 실제 게임과 시험판을 구분

정리시 `src/pistol_hero.py` 확인: FLOW=hero_pistol_flow_v3, GAIT/IDENTITY=hero_pistol_gait_v4/identity, MELEE=hero_redjacket_motion_v1, K=32/54. **기본 게임에는 새 라이플11장이 아직 연결되지 않았다.** Claude 변경이 계속될 수 있으므로 연결 전 owning source 재확인.

- tools/run_rifle_walk_trial.py: 이전64px 상체v2 그림을 기존 권총 게임에 임시 연결했던 별도 실행기. 분리감 지적 후 보류.
- tools/run_rifle_shoulder_trial.py: 거절된 견착도트 수정 실행기. 로딩/상태검사 통과했어도 최종 연결 금지.
- 두 시험판 모두 HUD/피해/탄약/장전은 기존 권총 규칙이었다. 새 라이플 밸런스 구현 증거 아님.
- **새96px 그림을 옛64px _blit로 그대로 그리지 말 것.** 인물 world높이, 피벗/바닥, 총구좌표, 좌우반전, 보폭·거리위상, 조준전환을 확인하고 별도시험으로 연결한다. 게임 src/커밋은 Claude 담당, 다른 사람 변경을 덮지 않는다.

## 7. UI 3풍 비교 · 독립 작업

`assets/characters/concepts/ui_style_compare_v1/`의 A=한국일상재난물건, B=오염계측/기록, C=생존자수첩. A/B/C960×540, compare2880×540. 같은장면/체력60%/권총4of7/부품2of4+탄종/경험치40%/알림. **풍 선택 미확정, 게임 미적용.**

- 자체검수 UI19.4236%(내부여백포함), 팔레트밖0%/순수흰색0/UI초록0/장면동일. 주한글22px/장면3배로 배율혼용 제한, 실제 동작/사운드는 README 제안만.
- [UI README](../../assets/characters/concepts/ui_style_compare_v1/README.md), [Claude 독립검수 요청서](requests/2026-11-30_UI풍3안_독립검수.md). 영화 부산행 포스터/장면/로고/폰트·실제 정부 문구 모방 금지.

## 8. 그림 공유와 인수인계 범위

- 프로젝트 안의 그림/시연/pxo/원본/실제 생성문을 색인과 SHA256 manifest로 연결. [갤러리](GRAPHICS_GALLERY.html)는 로컬에서 열어 확인하며 실패/후보 라벨을 유지한다.
- 사용자 첨부7장(4번째발오류 추가): `assets/characters/references/user_feedback_2026-11/`에 원본 복사와 SHA검증. 원래 Temp가 삭제돼도 프로젝트 보관본 사용 가능.
- 본 대화 도구 원본 PNG10장: `assets/characters/references/generated_thread_2026-11/`로 복사·SHA검증. **미채택 원화도 포함**, 전부 적용하지 말 것.
- 로컬 공유 ZIP: `tmp/graphics_handoff_2026-11-30.zip`. 폴더 구조 보존, 그림/문서/제작자료 묶음. src·설치환경·모든게임리소스를 담은 완전한 게임 배포본 아님.
- **Claude Code가 같은 프로젝트를 열면 바로 읽을 수 있다.** 다른PC에는 ZIP을 풀어 전달하고, 로컬 파일 접근 없는 일반 Claude 채팅에는 그 환경이 지원하는 문서/PNG를 첨부한다. ZIP 자체의 업로드 지원을 확인한 것은 아니다. 클라우드 업로드·GitHub 푸시·원격 공유 완료를 의미하지 않는다.
- 온라인 공유가 필요하면 Claude가 관련 변경의 내용/기밀/용량을 확인하고 사용자 요청 범위로 커밋·푸시한다. 이 정리 작업에서는 커밋/푸시하지 않았다.

## 9. 끝내기 전 인수인계

- 한 일: 기존 그래픽 이력과 현재 상태 통합, 최신/보류/거절 분리, 피드백/생성원본 프로젝트 보관, 갤러리/파일색인/ZIP 준비.
- 남은 일: 새11장 사용자 시각확인·Claude 독립검수·접지/전환 보완·게임 시험연결. 그 뒤 사격/장전/다른방향/칼 작업. UI는 별도 풍선택 대기.
- 다음 첫 단계: 이 문서1절과 최신 ready_walk.gif/전체시트 실제 확인. 자동으로 거절시안 실행하거나 새동작 대량제작부터 하지 않는다.
- 실패한 것: 4절에 정리. 공유 정리 자체 실패는 없음.
- 고치던 파일: docs/collab/의 시작문서/인수인계/색인/갤러리/manifest/보관본, assets/characters/references/ 보관파일, tools/package_graphics_handoff.py, COLLAB_BOARD/HERO_MOTION_STATUS. 게임 코드 변경 없음.
