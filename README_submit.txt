눈 깜빡임 모니터 (컴퓨터비전 텀프로젝트 · 한건희)
웹캠으로 분당 깜빡임 횟수와 불완전 깜빡임 비율을 측정합니다. 의료 진단 도구가 아닙니다.


[실행 방법]  이 폴더에서 명령 프롬프트를 열고

  1) pip install -r requirements.txt

  2) 샘플 영상으로 실행:  python main.py --source samples/grid_s1_demo.mp4
     웹캠으로 실행:       python main.py --source 0


[조작]
  s  감지 시작      e  감지 종료(결과 화면)      q  프로그램 끄기


[환경]  Python 3.12, OpenCV 5.0.0, MediaPipe 1.2.3


[폴더]
  main.py   실행 파일
  src/      기능별 코드 (얼굴 점, EAR, 깜빡임 판정, 통계, 화면)
  models/   얼굴 점 모델, 직접 학습한 눈 CNN
  samples/  시연용 영상 (GRID corpus, CC BY 4.0)
  eval/ train/  성능 비교 · CNN 학습 코드 (공개 데이터 원본이 있어야 실행)
  docs/     실험 결과(results.md), 개발 일지(devlog.md), 참고 문헌·데이터 출처(references.md)
