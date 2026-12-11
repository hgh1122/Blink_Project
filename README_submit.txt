화면 사용 중 눈 깜빡임 모니터
컴퓨터비전 기말 대체 텀프로젝트 · 한건희 (군산대학교 컴퓨터정보공학과)

웹캠으로 분당 깜빡임 횟수와 불완전 깜빡임 비율을 실시간으로 측정하고,
깜빡임이 줄거나 불완전 깜빡임이 늘면 휴식을 알려 주는 프로그램입니다.
의료 진단 도구가 아닙니다.


1. 실행 방법 (Windows, Python 3.12)
------------------------------------------------------------
  pip install -r requirements.txt

  python main.py --source samples/grid_s1_demo.mp4     샘플 영상으로 실행 (웹캠 없이)
  python main.py --source 0                            웹캠으로 실행
  python main.py                                       실행 후 웹캠 / 영상을 번호로 고름

  * 웹캠이 안 열리면: python main.py --source 0 --backend msmf  (또는 dshow)
  * 반드시 이 폴더 안에서 실행 (models/, samples/ 를 상대 경로로 찾음)


2. 조작
------------------------------------------------------------
  s  또는 [시작] 버튼   감지 시작 (웹캠: 얼굴을 타원 가이드에 맞추면 초록색 → 3초 보정 후 시작)
  e  또는 [종료] 버튼   감지 종료 → 분석 화면
  h                     도움말
  m                     얼굴 그물망 478점 켜기 / 끄기
  스페이스              일시정지
  q  또는 창 닫기       프로그램 종료

  종료하면 outputs/ 폴더에 분석 그림(.png)과 깜빡임 기록(.csv)이 저장됩니다.


3. 확인한 실행 환경
------------------------------------------------------------
  Python 3.12 / OpenCV 5.0.0 (opencv-contrib-python 5.0.0.93) / MediaPipe 1.2.3
  numpy 2.5 / matplotlib 3.11 / Pillow 13.0
  - 새 가상환경에 requirements.txt 만 설치하고 샘플 영상으로 끝까지 실행 확인
  - 노트북 웹캠: 약 30 FPS 실시간 처리
  - TensorFlow 는 main.py 실행에 필요 없음 (CNN 학습·비교 코드에만 필요)


4. 폴더 구성
------------------------------------------------------------
  main.py              실행 파일: 입력 → 얼굴 점 → EAR → 깜빡임 판정 → 통계·알림 → 화면
  src/face_eye.py      MediaPipe FaceLandmarker 로 얼굴 478점, 눈 6점 찾기
  src/openness.py      눈 개방도 EAR 계산
  src/blink.py         깜빡임 상태 머신, 완전 / 불완전 판정, 연속 깜빡임 분할
  src/stats.py         최근 60초 분당 깜빡임, 불완전 비율
  src/alert.py         휴식 알림 조건
  src/session.py       화면 흐름 (대기 → 얼굴 맞추기 → 감지), 얼굴 가이드, 버튼, 분석 화면
  src/camera.py        웹캠 읽기 스레드
  src/ui.py            아래 패널 (EAR 그래프, 수치), 한글 글자
  src/eye_patch.py     CNN 입력용 눈 패치 자르기
  models/              face_landmarker.task (MediaPipe), eye_cnn.keras (직접 학습한 눈 CNN)
  samples/             시연용 샘플 영상
  eval/                정확도 평가, CNN · 최신 모델(BlinkLinMulT) 비교 코드
  train/               눈 열림 / 닫힘 CNN 학습 코드
  labels/grid/         GRID 영상 깜빡임 정답 라벨
  docs/results.md      실험 결과 표
  docs/devlog.md       개발 중 문제와 해결 과정
  docs/references.md   참고 문헌

  * eval/, train/ 은 공개 데이터 원본이 data/ 폴더에 있어야 실행됩니다.
    데이터 원본은 용량과 라이선스 때문에 넣지 않았습니다.


5. 데이터 출처
------------------------------------------------------------
  GRID audiovisual sentence corpus (Cooke et al., 2006) · CC BY 4.0
    - samples/grid_s1_demo.mp4 는 화자 s1 의 영상 10개(각 3초)를 이어 붙인 것
  Talking Face Video (FGNet)
  Eyeblink8 (Fogelton & Benesova, 2016) · GPL-3.0
  MediaPipe Face Landmarker 모델 · Apache 2.0
