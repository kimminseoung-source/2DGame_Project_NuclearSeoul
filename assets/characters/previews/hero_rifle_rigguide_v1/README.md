# 실제 CC0 보행 관절 기준 · 2026-11-30

사용자 오픈소스/리깅의 정형화된 장점을 참고해 작업계속 요청에 따라, 설치된 **Blender5.2.3 LTS**로 로컬 **Quaternius Universal Animation Library(CC0)**를 실제 읽었다. 새설치 없음. 기존원본파일 변경 없음.

- source: `assets/source3d/quaternius_animation_library/Unreal-Godot/UAL1_Standard.glb`, License.txt 원본은 CC0_License.txt로 복사.
- action: `Walk_Loop`, frame_range0..32. evaluated armature의 실제 world-space 관절을0..31 총32시점 추출. 설계해서 그린 가상의 IK 좌표가 아님.
- 보행 시작위상을 오른발접촉에 맞춰16/20/24/28/0/4/8/12 순서로 샘플. **4번째는frame28, 왼발전진 / 5번째는frame0, 왼발접촉 참고**.
- guide_sheet.png / guide_walk.gif: 왼다리 L=파랑, 오른다리 R=주황. 도식의 팔은 원본의 맨손보행이므로 라이플팔자세가 아니다. **하체/위상 참고용**이며 새캐릭터의 최종3D외형이 아님.
- rig_walk_joints.json:32시점 실제관절 / guide_sequence.json:8키 순서와투영 / source_validation.json:sourceSHA보존·뼈길이범위. 그림 발바닥과 실세계 접지점의 고정검사가 아님.
- 읽은rig/action을 별도 `assets/source3d/scenes/hero_rifle_guidance_v1/cc0_walk_reference.blend`에 저장. source3d 원본은 수정하지 않았다. 공동규칙에 따라 이 .blend/source GLB는 공유ZIP/커밋에 포함하지 않음; 같은PC에서만 해당 경로 사용, 다른PC는 CC0원본과스크립트로 재현.

실행: Blender background + `tools/blender/inspect_walk_library.py` / `export_cc0_walk_guide.py`, 이후 Pillow Python으로 `tools/sprites/render_cc0_walk_guide.py`. 필요한 것은 실제 CC0동작의 좌우 식별기준이며, 2D최종원화에 자동리깅을 적용한 것으로 보고하지 않는다.
