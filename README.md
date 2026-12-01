# 화면 사용 중 눈 깜빡임 모니터

웹캠으로 분당 깜빡임 횟수와 불완전 깜빡임 비율을 실시간 측정하고 휴식을 알려 주는 프로그램.
(컴퓨터비전 기말 대체 텀프로젝트, 의료 진단 도구 아님)

## 실행 방법
1. `pip install -r requirements.txt`
2. `python main.py`
3. `q` 키로 종료

## 개발 환경
- Python: (기입)
- OpenCV: (기입)
- TensorFlow / Keras: (기입)

## 데이터 출처
- (사용한 공개 데이터셋 이름과 링크, 라이선스 기입)

## 리눅스 서버(Docker) — CNN 학습·평가용
서버에는 웹캠·화면이 없으므로 `main.py`(웹캠 실행)는 Windows에서, 학습·평가 스크립트만 Docker에서 실행한다.
- 이미지 빌드 + 백그라운드 실행: `docker compose up -d --build` (터미널을 꺼도, 서버 재부팅 후에도 계속 실행됨)
- 셸 접속: `docker compose exec blink bash` (나가도 컨테이너는 유지)
- 학습을 백그라운드로 돌리고 로그 저장:
  `docker compose exec -d blink bash -c "python train/train_eye_cnn.py > train/train.log 2>&1"`
  → 진행 확인: `tail -f train/train.log`
- 정지: `docker compose down`
- 환경: Python 3.12, OpenCV 5.0.0 (contrib, headless), TensorFlow 2.21.0 / Keras 3 (GPU), MediaPipe 1.2.3
- 프로젝트 폴더가 `/workspace`로 마운트되므로 `models/`, `docs/` 등에 저장한 결과는 서버 폴더에 그대로 남는다.
