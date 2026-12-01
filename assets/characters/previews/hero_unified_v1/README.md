# 칼 기준 공통 캐릭터 정지 비교

2026-11-28 사용자 확정: "네 이 기준에 맞게 작업을 하세요". **원래 칼 캐릭터의 얼굴·체형·의상·색감으로 총과 칼을 통일**한다. 현재 결과는 정지2자세의 첫 통일본이며 전체 애니메이션 완료가 아니다.

## 바로 확인

- `weapon_comparison_4x.png`: 왼쪽 선택한 칼v3, 오른쪽 공통 캐릭터 라이플.
- `sword_idle.png` / `rifle_aim.png`:64×64 RGBA, 같은 머리·하체·발높이58.
- `hero_common.pxo`: 실제 Pixelorama1.2.4용 프로젝트,2프레임(칼/라이플)·3레이어. 공통머리/하체는 잠금·연결셀, 팔/무기/상체는 자세별 편집 레이어. 새 캐릭터를 무기마다 별도 생성하는 기준으로 돌아가지 않는다.
- `common_head.png`, `common_lower.png`, `sword_upper.png`, `rifle_upper.png`: 프로젝트 원본레이어 PNG.
- `pixelorama_verified.png`: Pixelorama가 실제 프로젝트를 읽고 내보낸128×64 시트. 제작PNG두장과 알파/보이는 색 픽셀 일치를 검사했다.

## 실제 사용한 도구와 검수

- 내장image_gen: 원래 칼그림을 참조한 라이플 자세 원화 `rifle_pose_reference.png`. 오픈소스 생성 모델을 실행한 것은 아니다. 원문은 `prompt.txt`.
- Pillow/NumPy: 원화 정규화, 칼 팔레트에 의상색 맞춤, 원래 머리·하체 공유, 비교/수치 검사. PixelOE 미적용.
- **Pixelorama1.2.4 포터블 설치·실행**: `C:/Users/doboh/busan_ai/tools/pixelorama-1.2.4/portable/Pixelorama-Windows-64bit/Pixelorama.exe`. 공식GitHub 무료ZIP을 사용했다. headless로 .pxo 열기/내보내기를 실제 수행했다. GUI에서 손으로 직접 그렸다고 주장하지 않는다.
- 자체검사: 머리 영역 동일, y43이하 하체 동일, 칼v3 전체 픽셀 보존, 두자세 발높이58, 반투명0. 라이플의 상체/팔은 다르며 같은얼굴/하체만으로 전체 미감·손동작 통과를 주장하지 않는다.
- 별도 GPT 독립 검수 결과는 `independent_review.md`. Claude 검수·사용자 승인·게임 연결은 별도다. 기존src·원본·이전시안은 수정하지 않았다.

## 재현

프로젝트 루트에서 기존Python으로 실행:

```powershell
& 'C:/Users/doboh/busan_ai/pixeloe_trial/.venv/Scripts/python.exe' tools/sprites/build_unified_hero_v1.py --pixelorama 'C:/Users/doboh/busan_ai/tools/pixelorama-1.2.4/portable/Pixelorama-Windows-64bit/Pixelorama.exe'
```

프로젝트 저장형식은 공식v1.2.4 소스의 Project/PixelCel/PixelLayer/OpenSave 구조를 대조했다. .pxo를 직접 생성한 뒤 실제프로그램에서 열고 내보내기까지 검증했다. 향후 수정도 공통프로젝트/레이어를 유지하고 칼/라이플 비교를 다시 확인한다.
