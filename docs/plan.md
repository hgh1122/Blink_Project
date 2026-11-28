# 개발 계획·진행 상황 (세션 인수인계 문서)

> **어느 세션이든 작업 시작 전에 이 파일을 읽는다.** 결정이 생기거나 진행 상태가 바뀌면 이 파일을 갱신하고 커밋한다.
> 이 문서는 대화 내용을 대신한다. 새 세션은 이전 대화를 볼 수 없으므로, 여기 없는 결정은 "아직 안 정함"으로 본다.
> 최종 갱신: 2026-11-28 (Windows PC 세션)

---

## 0. 진행 방식 (사용자 결정, 2026-11-28 — 모든 세션 공통)

- **Claude는 코드를 채팅으로 보여 주고, 사용자가 직접 타이핑한다.** Claude는 프로젝트 코드 파일(`main.py`, `src/*.py`, `train/`, `eval/`)을 직접 쓰거나 고치지 않는다.
- 코드를 보여 줄 때 함께 설명할 것: 함수별 입력 → 리턴, 실행 흐름, 변수 값 변화(shape·dtype·범위), C와 비교한 문법.
- 사용자가 타이핑·실행한 뒤 코드/출력을 붙이면 Claude가 리뷰한다. 한 단계 60줄 이하.
- 문서(`docs/`) 수정과 환경 셋업은 사용자 확인 후 Claude가 해도 된다. 커밋·push는 사용자가 한다.

## 1. 한 문장 요약

영상의 각 프레임에서 **눈이 얼마나 떠 있는지 숫자(개방도)**로 바꾸고, 그 숫자의 **시간 변화**를 보고 깜빡임 횟수와 불완전 깜빡임 비율을 센다.

## 2. 작업 환경 (확정)

```
Windows PC  ← 1단계 개발·실행(--show)·시연·최종 확인  (화면·웹캠은 여기에만 있음)
   │  git push / pull
GitHub  git@github.com:hgh1122/Blink_Project.git (private, 원격 저장소 origin)
   │  git push / pull
학교 서버 TASMAN  /home/ghhan/Blink_project/blink_project
                  Docker 컨테이너 blink-dev (상시 실행, GPU) ← 2단계 CNN 학습·평가
```

- Windows 셋업 절차: `docs/windows_setup_guide.md` (셋업 전용 지시서). **2026-11-28 Windows 셋업 완료** — 작업 폴더 `C:\Users\HGH\Documents\cv_ghhan\Blink_Project` (GitHub HTTPS clone), `uv venv --python 3.12 .venv` + `uv pip install -r requirements.txt`, 확인 결과 Python 3.12.16 / OpenCV 5.0.0 / numpy 2.5.5 / mediapipe 1.2.3 / `mp.solutions` 없음 / `FaceDetectorYN` 있음, FaceLandmarker 로드 OK. **남은 것: 5-5 테스트 영상으로 창 띄우기 (영상 촬영 대기)**
  - uv로 만든 `.venv`에는 `pip`이 없다 → 패키지 설치는 `uv pip install ...` 사용
  - 다른 PC에서도 같은 순서: clone → `uv venv --python 3.12 .venv` → `uv pip install -r requirements.txt`
- 서버 Docker: `docker compose exec blink python ...` (Python 3.12, OpenCV 5.0.0, MediaPipe 1.2.3, TF 2.21 GPU)
- 서버에는 화면이 없다 → 서버에서 테스트할 때는 `--show` 없이 결과를 `outputs/`(gitignore)에 파일로 저장.
- 테스트 영상: 웹캠이 보류 중이므로 휴대폰 셀카 영상 `samples/blink_test01.mp4` 사용 예정 (**아직 촬영 안 함**). 촬영 시 직접 센 깜빡임 횟수를 기록.

## 3. 모듈 구성 (데이터 흐름)

```
[프레임] → ① 얼굴·눈 찾기 → ② 개방도 계산 → ③ 깜빡임 판정 → ④ 통계·알림 → ⑤ 화면 표시
main.py    face_eye.py       openness.py      blink.py         blink.py       ui.py
```

| # | 파일 | 하는 일 | 입력 → 출력 | 수업 연결 | 상태 |
|---|---|---|---|---|---|
| 0 | `main.py` | 입력(영상/웹캠) 열기, 루프에서 ①~⑤ 호출, FPS, `--source/--show/--save` | 파일·웹캠 → 프레임 | 2장 | 🔄 사용자가 직접 다시 작성 중. 1단계(영상 열기·프레임 루프·q 종료, 경로 하드코딩) 완료 `44ef739`. 다음: 2단계 `--source/--show/--save` 인자 + FPS 표시. (서버 세션의 원래 1차 버전은 `git show 949796a:main.py` 로 참고) |
| ① | `src/face_eye.py` | MediaPipe FaceLandmarker로 눈 주변 6점×2 좌표 | 프레임(BGR) → 눈 좌표 | 10.3 | ⏳ **다음 작업** |
| ② | `src/openness.py` | EAR 계산 (2단계에 CNN 방식 추가, 교체 가능하게) | 눈 좌표 → 숫자 | 기하 / 7~8장 | ⬜ |
| ③ | `src/blink.py` | 기준값 보정, 상태 머신(열림→닫힘→열림), 불완전 판정 | 개방도 시계열 → 깜빡임 이벤트 | 10장(시간 축) | ⬜ |
| ④ | `src/blink.py` | 최근 N분 분당 횟수·불완전 비율, 알림 조건 | 이벤트 → 통계 | 6장 비전 에이전트 | ⬜ |
| ⑤ | `src/ui.py` | 눈 점, 개방도 그래프, 수치, 알림 문구 그리기 | 모든 값 → 화면 | 2장 | ⬜ |
| + | `train/`, `eval/` | 눈 열림/닫힘 CNN 학습, 규칙 vs CNN vs MediaPipe 비교 | 데이터셋 → 모델·결과표 | 8장 | ⬜ (2단계) |

**교재 10.3 예제와의 차별점:** 교재는 얼굴 그물망을 그리는 데서 끝난다. 이 프로젝트에서 MediaPipe는 ①뿐이고 핵심은 ②~④(점 → 숫자 → 시간 축 판정 → 통계).

## 4. 결정 사항

| ID | 주제 | 상태 | 결정 내용 / 후보 |
|---|---|---|---|
| D0 | 얼굴·눈 위치 방법 | ✅ 확정 | A안 MediaPipe FaceLandmarker (Tasks API). `mp.solutions`는 1.2.3에 없음 |
| D1 | 개방도를 어떤 숫자로 | ✅ 확정 (2026-11-28) | **1단계: EAR 직접 계산.** 2단계: 눈 영역 **CNN** 추가해 비교. MediaPipe `eyeBlinkLeft/Right` 블렌드셰이프 점수는 **비교용 기준선**으로만 사용 (주 방법으로 쓰지 않음 — "라이브러리 출력만 쓴 것"이 되므로) |
| D2 | 깜빡임 1회 판정 규칙 | ⬜ 다음에 정함 | 후보: 기준값(처음 N초 평균 EAR) × k 이하면 "닫힘", 최소 연속 프레임 수, 열림 복귀 조건(히스테리시스) |
| D3 | 불완전 깜빡임 기준 % | ⬜ | "한 번의 깜빡임 동안 개방도 최솟값이 기준값의 X% 이상이면 불완전". X는 사용자와 상의 후 `docs/results.md`에도 기록 |
| D4 | 알림 조건 | ⬜ | 예: 최근 5분 분당 깜빡임 N회 이하 또는 불완전 비율 Y% 이상. 진단 표현 금지 |
| D5 | 화면 구성 | ⬜ | OpenCV 창(단순) vs 6장 PyQt(수업 연결 강화) |
| D6 | CNN 데이터·입력 | ⬜ | 후보: MRL Eye(적외선), CEW. 입력 크기, `cnn_base.py` 구조 확장 |
| D7 | 비교 실험 설계 | ⬜ | 규칙(EAR) vs CNN vs MediaPipe 점수 / 공개 데이터(Eyeblink8 등) vs 내 영상 / 지표: 정밀도·재현율·분당 오차·FPS |

## 5. 다음 작업: ① `src/face_eye.py`

설계 (합의된 방향, 코드는 아직 없음):
- `FaceEyeDetector` 클래스: 생성 시 FaceLandmarker 로드(`models/face_landmarker.task`, 커밋됨), `detect(frame_bgr, timestamp_ms)` → 얼굴 없으면 `None`, 있으면 `{"right": (6,2) float32 픽셀좌표, "left": (6,2), "blend": {"eyeBlinkLeft":…, "eyeBlinkRight":…}}`
- EAR용 6점 인덱스 (순서 p1~p6 = 눈꼬리, 위 2점, 반대쪽 눈꼬리, 아래 2점):
  - 오른쪽 눈(촬영된 사람 기준, 화면에서는 왼쪽): `[33, 160, 158, 133, 153, 144]`
  - 왼쪽 눈: `[362, 385, 387, 263, 373, 380]`
  - EAR = (|p2−p6| + |p3−p5|) / (2·|p1−p4|)  ← ②에서 구현
- 주의: MediaPipe 입력은 RGB(`cv.cvtColor`), VIDEO 모드의 timestamp는 단조 증가 정수 ms(영상은 `프레임번호 × 1000 / fps`)
- 블렌드셰이프 이름의 좌/우가 사람 기준인지 화면 기준인지는 **확인 안 함** → 실제 영상으로 확인 후 기록
- 모듈 단독 테스트: `if __name__ == "__main__":` 에서 이미지/영상 1프레임을 받아 눈 점을 그려 `outputs/`에 저장 (서버에서도 실행 가능하게)
- 진행 방식: 0장 규칙(Claude가 코드를 보여 주고 사용자가 타이핑), 60줄 이하, 블록 주석, 실행 확인 후 다음으로. 그다음 `main.py`에 연결.
- 순서: `main.py` 2단계(인자·FPS)를 먼저 끝낼지, `face_eye.py`로 바로 갈지는 테스트 영상 준비 상황에 따라 정한다.

## 6. 막혔던 문제 (devlog 후보 — 사용자가 `docs/devlog.md`에 옮겨 적을 것)

| 날짜 | 문제 | 원인 | 해결 |
|---|---|---|---|
| 11-18 | Docker에서 OpenCV가 5.1로 바뀜 | mediapipe가 `opencv-contrib-python`(최신)을 의존성으로 설치 | 전부 제거 후 `opencv-contrib-python-headless==5.0.0.93`만 설치 |
| 11-18 | TF가 GPU를 못 찾음 | pip CUDA 라이브러리 중 `libcusolver.so.11` 검색 경로 누락 | Dockerfile에 `LD_LIBRARY_PATH` 지정 → RTX 5090 ×2 인식 |
| 11-18 | Windows 웹캠이 안 열림 | OpenCV 5.0 `CAP_DSHOW` + 번호 지정 실패 (원인 미확정) | 보류, 영상 파일로 개발 |
| 11-18 | Windows에서 mediapipe 없음 | Python 3.14 환경 | 3.12 가상환경으로 맞추기로 함 |
| 11-28 | Docker에서 FaceLandmarker 실행 실패 `libEGL.so.1` | slim 이미지에 EGL 없음 | Dockerfile에 `libegl1 libgles2` 추가 |
| 11-28 | Windows에 Python 3.12·`py` 런처 없음 (3.15, Store 바로가기뿐) | python.org 3.12 미설치 | 설치돼 있던 `uv`로 `uv venv --python 3.12` → 3.12.16 자동 다운로드 |

## 7. 변경 이력

- 2026-11-18: 프로젝트 압축 해제, Docker 환경, 서버 git 저장소
- 2026-11-28: GitHub 연결, Windows 셋업 지시서, 모듈 구성·D1 확정, 이 문서 작성, `main.py` 1차·얼굴 랜드마크 모델 커밋
- 2026-11-28 (Windows): Windows 셋업 완료(uv, Python 3.12.16), 진행 방식 확정(0장: 사용자 손코딩), `main.py`를 사용자가 직접 1단계부터 다시 작성
