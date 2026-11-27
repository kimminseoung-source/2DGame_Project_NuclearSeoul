# B안 PixelOE 도트화 (fullframe 02,05,08,11 -> walk_0~3.png)
- 도구: PixelOE 1.0.0 (`C:\Users\doboh\.pxoe_venv`), `pixeloe.torch.pixelize.pixelize` (python API; 최상위 `pixeloe.pixelize` 모듈은 없음).
- 처리: 알파>128 bbox로 인물 키 측정 -> 크롭(여백 pixel_size*2), 배경은 인물 평균색으로 채움 -> pixelize -> 알파는 마스크를 같은 격자로 BOX 축소 후 임계값 이진화(반투명 0) -> 인물 키가 37px가 되도록 최근접 리사이즈 -> 64x64 캔버스, 발바닥 y=58(idle과 같음), 가로는 idle 중심.
- 선택한 설정(c3): `pixel_size=10, thickness=3, mode='contrast', do_quant=True, num_colors=16, quant_mode='kmeans', no_post_upscale=True`.
- 시도한 설정: c1 (10,3,12,contrast) 어두운 윤곽 0%로 탈락 / c2 (8,2,12) 윤곽 약함 / c4 (12,4,10,k_centroid) 색 번짐·얼굴 훼손 / c3 (10,3,16) 윤곽·어두운 비율이 idle에 가장 가까워 선택.
- 한계: 머리를 idle 머리와 공유하지 않음(얼굴 재생성 그대로 도트화). 후처리 팔레트 정리 없음, 색 수 18~21(목표 10~16 초과).
- 시간: 설정 4종 시도·측정 포함 로컬 약 10분, 호출은 로컬 실행뿐(유료·API 없음).
