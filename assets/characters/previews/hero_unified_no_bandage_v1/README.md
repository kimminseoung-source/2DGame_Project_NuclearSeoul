# 붕대 없는 공통 캐릭터

2026-11-28 사용자 "네 붕대만 제거하는 버젼으로 가죠" 확정. 기존 공통 캐릭터의 얼굴/옷/체형/무기 자세를 유지하고 붕대만 제거했다.

- `weapon_comparison_4x.png`: 현재 칼/라이플 맨팔 비교.
- `bandage_before_after.png`: 왼쪽 기존/오른쪽 붕대제거.
- `sword_idle.png`: 붕대8px만 원래캐릭터의 피부음영으로 변경. 라이플 `rifle_aim.png`는 이미맨팔이므로 변경0.
- `hero_common_no_bandage.pxo`: **앞으로 사용할 공통 Pixelorama 프로젝트**. 연결된머리/하체·자세별팔/무기레이어, 칼/라이플2프레임. 이전붕대판은 별도원본으로보존.
- 자체검증: 붕대마스크밖변경0, 알파/실루엣/머리/하체/무기보존, 입력PNG/원본프로젝트 해시동일. 실제Pixelorama1.2.4로열고 내보낸2프레임은 제작PNG와보이는픽셀/알파일치.
- `validation.json`: 좌표별 전후색/해시/검사. 별도GPT시각검수는 `independent_review.md`에기록, Claude검수와구분.
- 전체걷기/공격은 아직이정지파일로완성한것이아니다. 기존붕대있는모든이전프레임을이번에수정했다고보고하지않는다. 후속동작은이맨팔기준을적용한다. 게임미연결·src미수정·커밋/푸시없음.

재현: 프로젝트루트에서 기존Python으로 `tools/sprites/remove_hero_bandage.py --pixelorama <Pixelorama.exe 절대경로>`. 위치는 상위공통판README와같다. Pillow/NumPy 국소픽셀편집과 Pixelorama실행이며 이미지재생성/PixelOE변환은하지않았다.
