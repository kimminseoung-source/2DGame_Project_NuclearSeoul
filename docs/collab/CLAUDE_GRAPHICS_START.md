# Claude에게 전달할 시작 지시문

최신 검수 결과: 제작·검수 분리 구성 끝남. 라이플 정지는 **최종 통과 없음**. 원래 칼 외형 유지, 목/개머리판과 발사손 수정이 다음 첫 단계. 공유 그림/보고서: assets/characters/previews/hero_original_rifle_redraw_v1/{diagnostic_comparison_v1_v2_4x.png,REVIEW_NATIVE.md}. A 얼굴 변화/B 머리 복원 후 목·총 연결 실패. 보행·사격 확장 및 게임 반영 보류.

아래를 새 Claude 대화에 그대로 전달하면 된다.

> **현재 최우선:** 사용자가 원래칼캐릭터 외형으로 전무기통일을 다시 확정했습니다. 기준은 hero_unified_no_bandage_v1/sword_idle.png(맨팔). 새96px캐릭터는최종외형미사용이며아래새외형진행기록은이력입니다. 기존라이플어깨/팔도다시그리기요청하여 hero_original_rifle_redraw_v1/정지후보를제작·검수중입니다. 사용자선택으로작업을 rifle_production/ rifle_review 하위세션과 tmp/graphics_sessions/20261130_original_rifle_01/로분리했습니다. GRAPHICS_SESSION_WORKFLOW.md와최신GRAPHICS_HANDOFF를먼저읽으세요. 정지견착검토후다음동작으로진행하며원래라이플전세트완료로해석하지마세요.

> **최신 추가:** 정형화기준 적용으로 `hero_rifle_rigguide_v1/`에 Blender+Quaternius CC0 실제관절 가이드를 만들고 `hero_rifle_rig_walk_v1/`에 4번째 왼발전진 수정후보를 저장했습니다. 먼저 그 폴더 README/4번째전후/sequence_review/walk.gif를 확인하세요. 다른7장불변·Pixelorama11장·브라우저재생확인. 전체자연스러움/접지/사용자승인/실게임은미완료입니다. 실제3D관절을AI편집에참고한것이며 최종캐릭터3D리깅이완성된것은아닙니다. 아래의 '4번째 이미지수정전'은구후보이력입니다.

> 이 저장소의 AGENTS.md와 docs/COLLAB_BOARD.md를 먼저 읽고 git status를 확인하세요. 이어 docs/collab/GRAPHICS_HANDOFF.md를 현재 기준으로 읽으세요. 예전 채팅을 추측해 이어붙이지 말고, 필요한 그림은 docs/collab/GRAPHICS_ASSET_INDEX.md와 GRAPHICS_GALLERY.html에서 찾아 실제로 보세요.
>
> 사용자가 새 라이플 전신 외형으로 시험 진행을 승인했습니다. 최신 후보는 assets/characters/previews/hero_rifle_new_v1/이며 낮춰들기·견착중간·견착3장과 보행8장, 96×96/몸높이56px입니다. ready_walk.gif, walk.gif, states_3x.png와 README/validation/prompts를 먼저 확인하세요. 새 동작 최종승인이나 게임 적용 완료는 아닙니다.
>
> 이전 hero_rifle_walk_v2는 분리감 지적, hero_rifle_shoulder_v2는 실제 플레이에서 '엄청 이상함 다시해야할듯'으로 거절됐습니다. 두 시안을 최신 완성본으로 연결하지 마세요. 얼굴/하체 픽셀이나 로딩 검사를 자연스러움 증거로 쓰지 마세요.
>
> 첫 작업은 최신11장의 팔·총·몸통/허리 연결, 좌우 발 교대, 시작·정지 전환을 독립 시각검수하고 문제를 보고하는 것입니다. 발 접지와 실보폭은 아직 검증하지 않았습니다. 새96px 자산을 이전64px 로더에 그대로 넣지 말고 게임에서 몸의 world높이를 유지할 배율/피벗/총구 좌표를 검토하세요. 사용자 주요주기 확인 후 별도 시험 연결로 진행하세요.
>
> 추가 사용자피드백: **4번째(walk_3)에서 왼발이 전진해야 하나 오른발이 다시 앞섭니다. 현재보행 채택보류/이미지수정전입니다.** 전체8키에 발을 식별표시해 재검수하세요. 새외형 전체교체순서는 docs/collab/GRAPHICS_REPLACEMENT_PLAN.md입니다. 보행확정→라이플→공통반응→칼/상호작용→별도게임시험→기본교체이며 맵/UI/게임규칙 전체를 다시 만드는 작업이 아닙니다.
>
> UI 비교3안은 assets/characters/concepts/ui_style_compare_v1/에 있으며 풍 선택 미확정입니다. docs/collab/requests/2026-11-30_UI풍3안_독립검수.md에 따라 별도로 검수하세요. 칼은 라이플 우선으로 보류입니다. 다른 작업의 dirty 파일을 덮어쓰거나 임의 커밋/푸시하지 마세요.

Claude Code가 같은 프로젝트를 열면 파일을 그대로 읽을 수 있다. 별도 환경에는 `tmp/graphics_handoff_2026-11-30.zip`을 프로젝트 루트 구조 그대로 풀어 전달한다. 로컬 접근 없는 일반 Claude 채팅은 ZIP을 푼 뒤 해당 환경이 지원하는 문서/PNG를 첨부한다. ZIP 자체의 업로드/열기 지원을 확인한 것은 아니다. ZIP은 그림/문서/제작자료 묶음이며 src와 실행환경을 포함한 완전한 게임 배포본은 아니다. 온라인 공유/원격 푸시는 하지 않았다.
