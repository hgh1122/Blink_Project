# 개발 일지

막힌 문제를 해결할 때마다 한 줄씩 추가한다. 발표의 "어려웠던 점" 슬라이드 재료.
발표 우선순위: ★★★ 꼭 넣기 / ★★ 시간 되면 / ★ 참고. 그림은 `docs/figures/`.

| 날짜 | 문제 | 원인 | 해결 | 전후 수치 | 발표 |
|---|---|---|---|---|---|
| 2026-11-18 | Docker에서 OpenCV가 5.0 → 5.1로 바뀜 | mediapipe가 `opencv-contrib-python`(최신)을 의존성으로 설치 | 전부 제거 후 `opencv-contrib-python-headless==5.0.0.93`만 설치 | 5.1 → 5.0.0 | ★★ |
| 2026-11-18 | TF가 GPU를 못 찾음 | pip CUDA 라이브러리 중 `libcusolver.so.11` 검색 경로 누락 | Dockerfile에 `LD_LIBRARY_PATH` 지정 | GPU 0개 → RTX 5090 ×2 | ★ |
| 2026-11-18 | Windows 웹캠이 안 열림 | OpenCV 5.0 `CAP_DSHOW` 번호 지정 실패 (원인 미확정) | 보류, 공개 데이터 영상으로 개발 | – | ★ |
| 2026-11-28 | `mp.solutions` 없음 (인터넷 예제가 안 됨) | MediaPipe 1.2.x에서 solutions API 제거 | Tasks API `FaceLandmarker` + `.task` 모델 사용 | – | ★ |
| 2026-11-28 | Docker에서 FaceLandmarker 실행 실패 `libEGL.so.1` | slim 이미지에 EGL 없음 | Dockerfile에 `libegl1 libgles2` 추가 | – | ★ |
| 2026-11-28 | Windows에서 mediapipe 설치 불가, Python 3.12·`py` 런처 없음 | 설치된 Python이 3.14/3.15뿐 | `uv venv --python 3.12` 로 3.12.16 가상환경 | – | ★ |
| 2026-11-28 | Talking Face 영상 fps가 30으로 읽힘 | avi 헤더 값과 실제 촬영 fps 불일치 | 라벨 `.txt` 시각 간격(0.04s)으로 실제 25fps 확인, `main.py --fps` 인자 추가 | 30 → 25 fps (시간 계산 오차 20% 제거) | ★★★ |
| 2026-11-29 | 깜빡임이 너무 빨라 화면으로 EAR 변화 확인 불가 | 깜빡임 0.1~0.4초 = 25fps에서 3~10프레임, 처리(190fps)가 재생보다 빠름 | 일시정지·한 프레임씩 넘기기(`space`), 영상 전체 EAR 그래프(`--plot`) | – | ★★ |
| 2026-11-29 | EAR 평균 0.63, 깜빡임 최소 0.50으로 비정상 | `openness.py` 평균식에서 변수 `l` 대신 숫자 `1` 오타 → `(r+1)/2`, 왼쪽 눈 미사용 | 그래프의 값 범위 이상으로 발견, 변수명 `ear_l`로 변경 + 평균 테스트 추가 | 평균 0.628 → 0.276, 최소 0.505 → 0.011 (`figures/ear_plot_bug_r_plus_1.png` vs `ear_plot_fixed.png`) | ★★★ |
| 2026-11-30 | 재현율 0.852, 놓침 9건 | 느리게 뜨는 깜빡임이 복귀 기준(0.85×기준)에 못 미쳐 0.5초 초과로 버려짐(5), 1~2초 긴 감음을 정답이 2회로 셈(4) | (임계값 스윕 후 결정) | R 0.852 | ★★★ |
| 2026-11-30 | pip install 후에도 ModuleNotFoundError | uv 가상환경엔 pip이 없어 전역 Python 3.11 pip이 실행됨, .venv 재생성으로 패키지 없음 | uv pip install -r requirements.txt, sys.executable로 확인 | – | ★ |