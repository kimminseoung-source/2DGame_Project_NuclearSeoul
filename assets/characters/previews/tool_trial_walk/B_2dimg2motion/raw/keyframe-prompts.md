# B안: 기준 분석 및 keyframe prompts

기준: hero_redjacket_motion_v1/idle.png, 64x64 RGBA. 기존 스크립트로 subject 282x360, canvas 750x828, 사방 여백 234px로 표준화. 축소/팔레트 정리는 하지 않는다.

## Identity lock
오른쪽을 향한 작은 성인 남성, 짧고 짙은 갈색 머리, 밝은 피부와 작은 옆얼굴, 붉은 재킷과 어두운 옷깃/안쪽 셔츠, 회갈색 바지, 짙은 부츠. 두 팔 두 다리, 큰 머리와 짧은 몸의 원본 비율, 계단진 도트 윤곽, 거친 작은 색면, 어두운 외곽 유지. 새 장신구/이펙트/리얼한 피부/매끈한 렌더 금지. 원본의 칼만 단일 어두운 권총으로 교체하고 양손으로 허리 앞에 낮게 든다. 기준 얼굴은 유지, 확대해 보이지 않던 눈/얼굴 장식은 만들지 않는다.

coordinateSpace: screen-space. activeLimb: camera-near forearm, from the visible near shoulder at torso screen-left to grip screen-right. anchorLimb: camera-far forearm, supports the same grip from its original shoulder. 두 손이 겹쳐 해부학적 좌우는 원본에서 판별 불가. weaponHand: near hand owns grip, far hand supports it; no swap, no second gun, no sword, no detached props. 총구는 screen-right 아래쪽, 발사 없음. 원본의 칼이 00/13에서 돌아오는 일을 막기 위해 무기 교체 기준 그림을 image_gen으로 먼저 만든 뒤 해당 그림을 loop baseline으로 고정한다. 이는 원본 칼 기준을 00/13에 복사하는 기본 규칙에서 사용자 무기 교체 지시에 따른 변경이다.

## Shared generation block
Use the supplied baseline as exact visual identity source, not loose inspiration. Preserve face, proportions, colors, pixel-block silhouette and outline language. Do not redesign, beautify, simplify or add details. Only replace sword with one compact dark pistol held two-handed low, then change gait poses. Near hand remains the grip owner connected to its original near shoulder; far hand remains supporting from its original far shoulder. No hand swapping or mirroring. Same apparent size, same foot baseline, fixed body center, complete body and gun inside each cell. Transparent background, generous gutters, no labels, shadows, scenery or effects.

## 02
Contact: near leg reaches screen-right with heel contacting ground, far leg trails screen-left with toe contact. Slight forward weight, upright head. Two-handed low pistol stays steady, elbows relaxed. Near and far arms retain their original shoulder connections and grip roles.

## 05
Down/weight acceptance: near front knee flexes, pelvis lowers slightly, far heel lifts and far knee begins moving forward. Head size and facial identity unchanged; both hands retain low pistol grip, no aiming or firing.

## 08
Passing/up: near leg supports beneath hip, far knee passes forward with the far boot clearly lifted. Pelvis rises slightly. Keep both legs distinguishable, complete feet, shoulders connected to unchanged two-handed low grip.

## 11
Opposite contact: far leg now reaches screen-right with heel contact; near leg trails screen-left on toe. Same stride extent and body scale as 02, reversed leg phase only. Both arms keep the same grip ownership, pistol points low screen-right.

## In-betweens
01: baseline -> 02; 03/04: 02 -> 05; 06/07: 05 -> 08; 09/10: 08 -> 11; 12: 11 -> identical baseline 13. Generate actual whole-body artwork with image_gen. No procedural motion or copied limbs. Four immutable keyframes 02/05/08/11 generated together in one sheet; eight in-betweens in two four-cell sheets with baseline and keys referenced.
