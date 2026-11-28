# Windows 개발 환경 셋업 지시서 (Claude Code Windows 세션용)

> 이 문서를 받은 Claude는 아래 절차대로 **Windows PC의 개발 환경 셋업**을 진행한다.
> 작성: 2026-11-28, 학교 리눅스 서버(TASMAN) 세션. "확인된 사실"은 서버에서 실제로 검증한 것이다.
> 이 문서만으로 진행할 수 있도록 필요한 파일 내용을 모두 포함했다.

---

## 1. 규칙 (반드시 지킬 것)

- 모든 답변은 **한국어**.
- 사용자는 C에 익숙하고 Python을 배우는 학생이다. 컴퓨터비전 기말 텀프로젝트(눈 깜빡임 모니터)이며, 발표에서 코드를 직접 설명해야 한다.
- 이번 세션의 범위는 **환경 셋업만**이다. 깜빡임 검출 기능(얼굴·눈 개방도·상태 머신)은 구현하지 않는다.
- 명령을 실행할 때마다 **무엇을 왜 하는지 한 줄**로 설명한다.
- 되돌리기 어려운 작업(폴더 삭제, 기존 `.venv` 삭제, 커밋·push)은 **사용자 확인 후** 한다.
- 버전이나 라이브러리 동작을 추측으로 단정하지 않는다. 확인이 안 되면 그렇다고 말한다.
- 사용자가 "시험 중"이라고 하면 구현·정답 코드를 주지 않는다.

---

## 2. 전체 구조 (사용자에게 설명할 그림)

```
Windows PC  ← 1단계 개발·실행·시연은 전부 여기서 (화면·웹캠이 여기에만 있음)
   │  git push / pull  (백업·동기화)
학교 서버 TASMAN  ← Git 원본 저장소 + Docker(GPU). 2단계 CNN 학습 때만 사용
```

---

## 3. 확인된 사실

### Windows PC (2026-11-18 사용자 실행 결과)
- 기존 폴더: `C:\Users\HGH\Documents\cv_ghhan\Blink_Project` (안에 `.venv`, `check_env.py` 있음)
- 기본 `python` = **3.14.7** → **mediapipe 설치 안 됨**
- OpenCV 5.0.0, `cv.FaceDetectorYN` 있음
- 웹캠: `cv.VideoCapture(0, cv.CAP_DSHOW)` 실패 — `VIDEOIO(DSHOW): backend is generally available but can't be used to capture by index` (원인 미확정, **이번 셋업에서는 보류**)
- 실수 이력: 가상환경을 켜기 **전에** 스크립트를 실행해 3.14로 돌아간 적이 있음

### 서버에서 검증된 버전 (Windows도 이것에 맞춘다)
| 항목 | 버전 |
|---|---|
| Python | **3.12** |
| OpenCV | **5.0.0** (`opencv-contrib-python==5.0.0.93`) |
| MediaPipe | **1.2.3** — `mp.solutions` **없음**, Tasks API(`FaceLandmarker`) 사용 |

### 저장소
- **원본은 GitHub: `git@github.com:hgh1122/Blink_Project.git`** (private, 브랜치 `main`). 학교 서버도 여기에 push/pull 한다.
- 저장소에 이미 `main.py`(1차), `requirements.txt`, `.gitignore`, `models/face_landmarker.task`, `docs/plan.md`가 들어 있다.
- **개발 진행 상황과 결정 사항은 `docs/plan.md`**에 있다. 셋업 후 개발은 그 문서를 기준으로 이어 간다.

---

## 4. 완료 기준

- [ ] 작업 폴더가 영문 로컬 경로이고 git 저장소다
- [ ] `.venv`가 Python 3.12, 패키지 설치 완료
- [ ] 버전 확인: `3.12.x 5.0.0 ... 1.2.3 False True`
- [ ] `models\face_landmarker.task` 다운로드 + 로드 테스트 통과
- [ ] `samples\` 영상으로 `python main.py --source ... --show` 창이 뜨고 FPS 출력
- [ ] VS Code에서 `.venv` 인터프리터 선택됨

---

## 5. 절차

### 5-1. 작업 폴더와 Git (GitHub에서 clone)

Windows에 GitHub 인증이 있는지 확인한다:
```powershell
git ls-remote git@github.com:hgh1122/Blink_Project.git
```
- 실패(`Permission denied (publickey)`)하면 둘 중 하나로 인증을 만든다 (사용자에게 어느 쪽인지 묻는다):
  - SSH: `ssh-keygen -t ed25519 -C "windows-blink"` → `type $env:USERPROFILE\.ssh\id_ed25519.pub` 출력을 사용자가 GitHub → Settings → SSH and GPG keys에 등록
  - HTTPS: `git clone https://github.com/hgh1122/Blink_Project.git` → Git Credential Manager가 브라우저 로그인 창을 띄움

기존 폴더는 지우지 말고 이름만 바꿔 보관한 뒤 clone한다 (사용자 확인 후):
```powershell
cd C:\Users\HGH\Documents\cv_ghhan
Rename-Item Blink_Project Blink_Project_old
git clone git@github.com:hgh1122/Blink_Project.git Blink_Project
cd Blink_Project
```
- 기존 `Blink_Project_old\.venv`는 Python 3.14라 재사용하지 않는다.
- `Blink_Project_old`에서 옮길 파일(`check_env.py`, 영상 등)이 있는지 사용자에게 묻는다.
- 부록의 `requirements.txt`, `.gitignore`, `main.py`는 저장소에 이미 있으므로 **clone한 파일을 그대로 쓴다** (부록은 참고용).

공통:
- `git config --global user.name` / `user.email`이 비어 있으면 사용자가 직접 입력하게 한다 (임의로 채우지 않는다).
- 경로에 **한글·OneDrive·Google Drive가 없어야** 한다 (OpenCV `imread`/`VideoWriter`가 한글 경로에서 조용히 실패함).

### 5-2. Python 3.12 가상환경

```powershell
py -0                              # 설치된 Python 목록
```
- 3.12가 없으면 사용자에게 python.org에서 **Python 3.12 (64-bit)** 설치를 요청하고 기다린다.

```powershell
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned   # Activate가 막힐 때만
.venv\Scripts\Activate.ps1
python --version                   # 반드시 3.12.x 확인 후 진행
python -m pip install --upgrade pip
pip install -r requirements.txt
```
- 설치 실패 시 `pip index versions mediapipe`로 Windows/3.12 배포 버전을 확인하고, 버전을 바꿔야 하면 **사용자에게 알린 뒤** 바꾼다.

### 5-3. 버전 확인

```powershell
python -c "import sys, cv2 as cv, numpy as np, mediapipe as mp; print(sys.version.split()[0], cv.__version__, np.__version__, mp.__version__, hasattr(mp,'solutions'), hasattr(cv,'FaceDetectorYN'))"
```
기대값: `3.12.x 5.0.0 2.x 1.2.3 False True`

- OpenCV가 5.0.0이 아니면 (mediapipe가 다른 버전을 끌고 오는 일이 서버에서 실제로 있었음):
  ```powershell
  pip uninstall -y opencv-python opencv-contrib-python opencv-python-headless opencv-contrib-python-headless
  pip install opencv-contrib-python==5.0.0.93
  ```
- 결과를 `README.md`의 "개발 환경"(Python/OpenCV 버전) 칸에 기입하자고 제안한다.

### 5-4. 얼굴 랜드마크 모델 + 로드 테스트

```powershell
curl.exe -L -o models\face_landmarker.task https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task
```
(저장소에 이미 커밋돼 있음: 3,758,596 bytes. **파일이 없거나 크기가 다를 때만** 위 명령으로 다시 받는다)

로드 테스트 — 서버에서 이 코드 그대로 통과 확인함. 빈 이미지라 `faces: 0`이 정상. 저장소에 남기지 않는다(임시 파일로 실행 후 삭제):
```python
import numpy as np, mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

opts = vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path="models/face_landmarker.task"),
    running_mode=vision.RunningMode.VIDEO,
    num_faces=1,
    output_face_blendshapes=True)
with vision.FaceLandmarker.create_from_options(opts) as lm:
    img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.zeros((480, 640, 3), np.uint8))
    r = lm.detect_for_video(img, 0)
    print("OK, faces:", len(r.face_landmarks))
```
참고(다음 단계용, 지금 구현하지 않음): MediaPipe 입력은 **RGB**, `detect_for_video`의 timestamp는 **단조 증가 정수 ms**. 인터넷의 `mp.solutions.face_mesh` 예제는 이 버전에서 안 된다.

### 5-5. 테스트 영상 + `main.py` 실행

- `samples\`에 영상이 없으면 사용자에게 요청한다:
  휴대폰 셀카, 화면 볼 때처럼 정면 50~60cm, 30초~1분, 720p/30fps,
  **촬영하면서 깜빡인 횟수를 직접 세서 기록**, 파일명 영문 `blink_test01.mp4` (아이폰 `.mov`도 가능)
- `main.py`는 저장소에 있다. 학생이 설명할 코드이므로 블록별 역할을 짧게 설명한다.

```powershell
python main.py --source samples\blink_test01.mp4 --show
python main.py --source samples\blink_test01.mp4 --save outputs\test01.mp4
```
확인: 창이 뜨는지 / 영상이 옆으로 누워 있지 않은지(휴대폰 회전 정보) / 기록 fps와 평균 처리 FPS

### 5-6. VS Code 설정

- `Blink_Project` 폴더를 VS Code로 연다 → `Ctrl+Shift+P` → "Python: Select Interpreter" → `.venv` 선택
- 새 터미널을 열었을 때 프롬프트에 `(.venv)`가 보이는지 확인

### 5-7. 마무리 커밋 (사용자 확인 후)

```powershell
git add .
git status          # outputs/, data/, .venv/ 가 안 올라가는지 확인
git commit -m "Windows 개발 환경 셋업"
git push
```
- 영상은 짧은 시연용만 커밋한다. 용량이 크면(수십 MB 이상) 사용자와 상의.

---

## 6. 알려진 함정

| 증상 | 원인 | 대처 |
|---|---|---|
| `No module named 'mediapipe'` | venv 안 켬 / 3.14 환경 | `(.venv)`, `python --version` 확인 |
| `cv.__version__`이 5.1 | mediapipe가 다른 OpenCV 설치 | 5-3 재설치 |
| `no attribute 'solutions'` | 1.2.x에서 solutions 제거 | Tasks API 사용 |
| `imread`가 `None`, `VideoWriter` 빈 파일 | 한글/클라우드 드라이브 경로 | 영문 로컬 경로 |
| `git push` 거부 (`updateInstead`) | 서버 작업 폴더에 커밋 안 된 변경 | 서버에서 커밋 후 `git pull` → push |
| 웹캠 `can't be used to capture by index` | OpenCV 5.0 DSHOW | 이번엔 보류 (영상으로 개발) |

---

## 7. 셋업이 끝나면 사용자에게 이 형식으로 보고

```
[셋업 결과]
- 작업 폴더: ... / Git: GitHub clone·push 성공 여부, 인증 방식(SSH/HTTPS)
- Python=..., OpenCV=..., mediapipe=..., numpy=...
- FaceLandmarker 로드: OK / 실패(오류)
- 영상 실행: 기록 fps=..., 처리 FPS=..., 회전 문제 유무
- 직접 센 깜빡임 횟수: ...
- 바꾼 파일: ...
- 막혔던 문제(devlog 후보): ...
- 다음 단계: 1단계-2 얼굴 → 눈 랜드마크 (src/face_eye.py)
```
셋업이 끝나면 `docs/plan.md`의 "Windows 셋업은 아직 안 함" 문구를 갱신하고 커밋·push한다.
그다음 개발은 `docs/plan.md`의 "다음 작업"부터 CV Tutor 방식으로 이어 간다 (셋업 세션의 "구현하지 않는다" 규칙은 셋업이 끝나면 해제).

---

## 부록 A. `requirements.txt`

```
# 웹캠 PC(Windows)용 — Python 3.12 권장 (서버 Docker와 같은 버전)
# 서버 Docker용은 requirements-docker.txt
opencv-contrib-python==5.0.0.93   # 서버와 같은 OpenCV 5.0, imshow 가능한 GUI 버전
mediapipe==1.2.3
numpy
matplotlib
# 2단계(CNN 추론)에서 추가: tensorflow
```

## 부록 B. `.gitignore`

```
# 공개 데이터셋 원본은 제출·저장소에 포함하지 않음
data/*
!data/.gitkeep
# 교재·안내문은 개인 참고용 (공유 저장소에 올리지 않음)
docs/ref/
# 파이썬 부산물
__pycache__/
*.pyc
.venv/
# 개인 설정
.claude/settings.local.json
# 실행 결과물 (영상, 그래프)
outputs/
```

## 부록 C. `main.py` 1차 버전 (서버에서 합성 영상으로 동작 확인됨)

```python
# ---------- 블록 1: import ----------
import argparse
import time
from pathlib import Path
import cv2 as cv


# ---------- 블록 2: 명령행 인자 ----------
def parse_args():
    p = argparse.ArgumentParser(description="눈 깜빡임 모니터")
    p.add_argument("--source", default="0", help="0=웹캠 번호, 그 외=영상 파일 경로")
    p.add_argument("--show", action="store_true", help="화면 표시 (서버에서는 쓰지 말 것)")
    p.add_argument("--save", default="", help="결과 영상 저장 경로 (예: outputs/result.mp4)")
    return p.parse_args()


# ---------- 블록 3: 메인 루프 ----------
def main():
    args = parse_args()
    if args.source.isdigit():                       # "0" → 웹캠
        cap = cv.VideoCapture(int(args.source))
    else:                                           # 그 외 → 영상 파일
        cap = cv.VideoCapture(args.source)
    if not cap.isOpened():
        raise SystemExit(f"입력을 열 수 없음: {args.source}")

    src_fps = cap.get(cv.CAP_PROP_FPS)              # 영상에 기록된 fps (웹캠은 0일 수 있음)
    n_total = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
    print(f"입력: {args.source} | 기록 fps {src_fps:.1f} | 총 프레임 {n_total}")

    writer = None
    n, t0 = 0, time.perf_counter()
    while True:
        ret, frame = cap.read()                     # frame: (H, W, 3) uint8 BGR
        if not ret:                                 # 영상 끝 또는 읽기 실패
            break
        n += 1
        proc_fps = n / (time.perf_counter() - t0)
        cv.putText(frame, f"frame {n}  proc FPS {proc_fps:.1f}", (10, 30),
                   cv.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

        if args.save:
            if writer is None:                      # 첫 프레임에서 크기를 안 뒤에 생성
                h, w = frame.shape[:2]
                Path(args.save).parent.mkdir(parents=True, exist_ok=True)
                fourcc = cv.VideoWriter_fourcc(*"mp4v")
                writer = cv.VideoWriter(args.save, fourcc, src_fps or 30.0, (w, h))
            writer.write(frame)

        if args.show:
            cv.imshow("blink monitor (q: quit)", frame)
            if cv.waitKey(1) & 0xFF == ord("q"):
                break

    # ---------- 블록 4: 정리, 결과 출력 ----------
    elapsed = time.perf_counter() - t0
    if n > 0:
        print(f"처리 {n}프레임 / {elapsed:.2f}s | 평균 처리 FPS {n / elapsed:.1f} "
              f"| 프레임당 {elapsed / n * 1000:.2f} ms")
    cap.release()
    if writer is not None:
        writer.release()
    if args.show:
        cv.destroyAllWindows()


if __name__ == "__main__":
    main()
```
