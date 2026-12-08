# 개발 계획·진행 상황 (세션 인수인계 문서)

> **어느 세션이든 작업 시작 전에 이 파일을 끝까지 읽는다.** 결정이 생기거나 진행 상태가 바뀌면 이 파일을 갱신한다 (커밋·push는 사용자가 한다).
> 이 문서는 대화 내용을 대신한다. 새 세션은 이전 대화를 볼 수 없으므로, 여기 없는 결정은 "아직 안 정함"으로 본다.
> 최종 갱신: 2026-12-01 (Windows PC 세션)

---

## 0. 진행 방식 (사용자 결정 — 모든 세션 공통, 반드시 지킬 것)

사용자는 C에 익숙하고 Python을 배우는 중이며, 발표에서 **모든 코드를 직접 설명**해야 한다.

### 0-1. 코드 작성 규칙
- **핵심 로직 함수(상태 머신, 판정, 정답 매칭 등)는 사용자가 손코딩**하고, 테스트·그래프·출력·인자 처리 코드는 붙여넣기를 허용한다 (2026-11-30 변경). 붙여넣은 블록은 사용자가 블록별 역할을 한 문장으로 설명하는 것으로 확인한다. 전체 파일을 보여 줄 때 손코딩 구간은 `# ✍ 손코딩 구간 시작/끝`으로 표시한다. Claude는 프로젝트 코드 파일을 직접 쓰거나 고치지 않는다.
- **항상 파일 "전체"를 보여 준다.** "이 줄을 이렇게 바꾸세요" 같은 부분 수정 조각은 금지 (사용자: 부분 수정은 2~3배 신경 써야 함). 새로 추가·변경된 줄은 전체 코드 안에 `# NEW` / `# FIX` 주석으로 표시.
- `TODO(학생)` 빈칸 방식은 쓰지 않는다 (사용자가 시도 후 거절).
- 한 단계는 한 기능. 코드는 `# ---------- 블록 N: 역할 ----------` 으로 나눈다.

### 0-2. 코드를 보여 줄 때 같이 설명할 것 (이 형식이 사용자에게 잘 맞았음)
1. **함수 구조**: 함수별 `입력 → 리턴` 표, C 함수 원형으로 바꿔 쓴 모습
2. **실행 흐름도**: 호출 관계, 루프·분기 (ASCII 그림)
3. **변수 값 변화 표**: 루프 회차별 / 처리 단계별 값, shape·dtype·범위 (예: `frame` (576,720,3) uint8 BGR)
4. **새 문법은 C와 비교**: 튜플 리턴 ↔ 출력 포인터, 들여쓰기 ↔ `{}`, `a or b` ↔ 삼항, view ↔ 포인터, `self` ↔ 구조체 포인터 등
5. 주의할 점 (조용히 틀리는 실수), 실행 명령, **확인할 것**, 변형 문제 1~3개

### 0-3. 진행 순서
- 코드 제시 → 사용자 타이핑·실행 → 사용자가 출력/오류 붙임 → Claude 리뷰 (틀린 곳은 고친 **전체 코드** + 무엇이 왜 틀렸는지) → 커밋 권유 → 다음 단계
- Claude는 검증용으로 **읽기 전용 확인·화면 없는 실행**(`python main.py --fps 25` 등)은 직접 해도 된다. 사용자 파일을 Read로 확인하고 리뷰하는 것도 OK.
- 문서(`docs/`)·발표용 그림(`docs/figures/`)·환경 셋업은 사용자 확인 후 Claude가 해도 된다. **커밋·push는 사용자가 한다.**
- **`docs/results.md`·`docs/devlog.md`는 Claude가 작성·갱신한다** (사용자 요청, 2026-12-01). 단계가 끝나면 측정값·분석·해결 과정을 Claude가 바로 기록하고, 사용자는 확인 후 커밋한다. 결정이나 진행 상태가 바뀌면 이 파일(`plan.md`)도 같이 갱신한다.
- 사용자가 "시험 중"이라고 하면 구현·정답 코드를 주지 않는다.

### 0-4. 단계가 끝날 때마다 Claude가 챙길 것 (발표 자료)
- **"이번에 남길 것"** 정리: devlog 한 줄(문제→원인→해결→전후 수치), `docs/results.md`에 들어갈 측정값, 발표용 그림
- **버그를 고치기 전에 "전" 상태를 먼저 캡처**한다 (2026-11-29 버그 그래프를 덮어써서 재현해야 했음)
- 발표용 그림은 `outputs/`(gitignore, 덮어써짐)가 아니라 **`docs/figures/`** 에 저장
- 커밋 메시지 제안 (코드 커밋과 문서 커밋은 나눔)

## 1. 한 문장 요약

영상의 각 프레임에서 **눈이 얼마나 떠 있는지 숫자(개방도 EAR)**로 바꾸고, 그 숫자의 **시간 변화**를 보고 깜빡임 횟수와 불완전 깜빡임 비율을 센다.

## 2. 작업 환경

```
Windows PC(들)  ← 1단계 개발·실행(--show)·시연  (화면·웹캠이 있는 곳)
   │  git pull / push
GitHub  https://github.com/hgh1122/Blink_Project.git (private, origin, 브랜치 main)
   │  git pull / push
학교 서버 TASMAN  /home/ghhan/Blink_project/blink_project
                  Docker 컨테이너 blink-dev (GPU) ← 2단계 CNN 학습·평가
```

- **작업 시작 전 `git pull`, 끝나면 커밋·`git push`.** pull 없이 두 PC에서 같은 파일을 고치면 충돌난다.
- 확인된 버전 (Windows, 2026-11-28): Python 3.12.16 / OpenCV 5.0.0 (`opencv-contrib-python==5.0.0.93`) / numpy 2.5.5 / mediapipe 1.2.3 / matplotlib 3.11.2. `mp.solutions` 없음 → Tasks API.
- 서버 Docker: `docker compose exec blink python ...` (Python 3.12, OpenCV 5.0.0, MediaPipe 1.2.3, TF 2.21 GPU). 서버엔 화면이 없으므로 `--no-show` 로 실행 (12-08부터 화면 표시가 기본).
- 웹캠: OpenCV 5.0 `CAP_DSHOW`로 안 열림 (보류). 지금은 공개 데이터 영상으로 개발.

### 2-1. 새 PC 셋업 (Windows, 경로에 한글·OneDrive 없는 곳)
```powershell
git clone https://github.com/hgh1122/Blink_Project.git
cd Blink_Project
uv venv --python 3.12 .venv           # uv 없으면: python.org 3.12 설치 후 py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1            # 막히면 Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
uv pip install -r requirements.txt    # uv 가상환경엔 pip 이 없음 → uv pip 사용
python -c "import sys, cv2 as cv, mediapipe as mp; print(sys.version.split()[0], cv.__version__, mp.__version__)"
```
그다음 2-2의 데이터를 받고 `python main.py --fps 25` 가 돌아가는지 확인. 자세한 절차·함정: `docs/windows_setup_guide.md`.

### 2-2. 데이터 (GitHub에 없음 — PC마다 다시 받기, `data/`는 gitignore)

출처: Blinking Matters https://www.blinkingmatters.com/research — **GPL3**, 발표 자료에 출처 표기. 원본은 제출물에 넣지 않는다.

```powershell
New-Item -ItemType Directory -Force data\talking_face, data\eyeblink8
curl.exe -L -o data\talking_face\talkingFace.zip https://www.blinkingmatters.com/files/upload/research/talkingFace.zip   # 약 20MB
curl.exe -L -o data\eyeblink8\eyeblink8.zip https://www.blinkingmatters.com/files/upload/research/eyeblink8.zip         # 약 298MB
Expand-Archive data\talking_face\talkingFace.zip -DestinationPath data\talking_face
Expand-Archive data\eyeblink8\eyeblink8.zip -DestinationPath data\eyeblink8
```

| 데이터셋 | 경로 | 크기·fps | 프레임 | 정답 깜빡임 |
|---|---|---|---|---|
| Talking Face | `data/talking_face/talkingFace/talking.avi` | 720×576, **실제 25fps (헤더는 30 — `--fps 25` 필수)** | 5000 | 61 |
| Eyeblink8 | `data/eyeblink8/eyeblink8/{1,2,3,4,8,9,10,11}/*_cam.avi` | 640×480, 30fps | 영상 8개, 약 7만 | 408 (합) |

- 파일 구성: `.avi` 영상 / `.tag` 프레임별 라벨 / `.txt` 프레임별 시각(초)
- `.tag` 형식: `#start` 다음 줄부터 `frameID:blinkID:NF:LE_FC:LE_NV:RE_FC:RE_NV:F_X:F_Y:F_W:F_H:LE_LX:LE_LY:LE_RX:LE_RY:RE_LX:RE_LY:RE_RX:RE_RY`. **blinkID = -1 이면 깜빡임 아님**, 같은 ID가 이어지는 구간이 깜빡임 1회.
- **좌우 주의:** `.tag`의 LE/RE는 **화면 기준**. 우리 코드의 `"right"`(사람 기준 오른쪽 눈 = 화면 왼쪽 눈)가 `.tag`의 LE에 해당 (첫 프레임 눈꼬리 좌표로 확인함).
- 원래 Talking Face 배포처(Manchester, FGNet)는 접속 안 됨 → Blinking Matters 판본(영상+깜빡임 라벨 포함)을 사용.
- `samples/blink_test01.avi` 는 talking.avi 의 사본 (커밋하지 않음). `samples/`는 **직접 촬영한 영상** 자리.

**GRID (2026-12-02 추가, 사람 간 일반화 평가 + 불완전 깜빡임 라벨용)**
- 출처: GRID audio-visual corpus, Zenodo record 3625687 (https://zenodo.org/records/3625687), **CC BY 4.0**. 발표 자료에 출처 표기, 원본 미제출.
- 화자별 `sN.zip` (약 400MB, 3초 클립 1000개, 360×288, 25fps `.mpg`). 압축 해제 위치: `data/grid/raw/sN/sN/*.mpg` (`__MACOSX/._*.mpg` 찌꺼기는 버림).
- 사용 화자 (1차): **s1, s2, s4~s10 (9명)**. s3·s11은 zip만 받아 둠, s12~ 다운로드 중이었음.
- 클립은 **이어 붙이지 않는다** (경계에서 자세·밝기가 갑자기 바뀌어 가짜 깜빡임이 생김). 클립 단위로 평가하고, 기준값은 화자별 보정 클립으로 고정(`fixed_base`).
- 화자당 평가 클립 40개(정렬 후 `[::25]`), 보정 클립 5개(`[12::200]`, 평가와 안 겹침).
- 순서: `uv run python -m eval.grid_ear` (EAR 캐시 → `outputs/ear_cache/grid/sN_{eval,calib}.npz`, 화자당 약 1분) → `uv run python -m eval.label_grid sN` (반자동 라벨링 → `labels/grid/sN.json`, **커밋 대상**)

## 3. 모듈 구성과 진행 상태

```
[프레임] → ① 얼굴·눈 찾기 → ② 개방도 계산 → ③ 깜빡임 판정 → ④ 통계·알림 → ⑤ 화면 표시
main.py    face_eye.py       openness.py      blink.py         blink.py       ui.py
```

| # | 파일 | 하는 일 | 입력 → 출력 | 수업 연결 | 상태 |
|---|---|---|---|---|---|
| 0 | `main.py` | 입력 열기, 루프에서 ①~⑤ 호출, FPS, 인자 | 파일·웹캠 → 프레임 | 2장 | ✅ 3단계 (아래 3-1) |
| ① | `src/face_eye.py` | MediaPipe FaceLandmarker로 눈 6점×2 + 블렌드셰이프 | 프레임(BGR) → 눈 좌표 | 10.3 | ✅ |
| ② | `src/openness.py` | EAR 계산 (2단계에 CNN 방식 추가) | 눈 좌표 → 숫자 | 기하 / 7~8장 | ✅ (규칙 방식) |
| ③ | `src/blink.py` | 기준값 보정, 상태 머신(v4), 불완전 판정 | EAR 시계열 → 깜빡임 이벤트 | 10장(시간 축) | ✅ v4 + 불완전(X=0.35) |
| ④ | `src/stats.py`, `src/alert.py` | 최근 N초 분당 횟수·불완전 비율, 휴식 알림(D4) | 이벤트 → 통계·알림 | 6장 | ✅ (12-05) |
| ⑤ | `src/ui.py` | 실시간 EAR 그래프, 수치, 알림 띠, `m` 키 얼굴 그물망, 한글(PIL) | 값 → 화면 | 2장 | ✅ (12-05) |
| ⑤-3 | `src/camera.py` | 웹캠 읽기 스레드(CamReader), 640x480 MJPG 설정 | 카메라 → 최신 프레임 | 2장 | ✅ (12-08, 노트북 확인 필요) |
| ⑤-2 | `src/session.py` | 웹캠 측정 흐름(대기→얼굴 가이드→보정→감지↔일시정지→분석 화면), 버튼(마우스 콜백)·도움말, 종료 분석 png/csv | 얼굴 결과 → 화면 상태 | 2·6장 | ✅ (12-08, 노트북 확인 필요) |
| + | `eval/`, `train/`, `src/eye_patch.py` | 정답 라벨과 비교, CNN 학습(눈 패치 32×32), 방법 비교 | 데이터셋 → 결과표 | 8장 | ✅ 공개 데이터 (12-07), 내 영상 남음 |

**교재 10.3 예제와의 차별점:** 교재는 얼굴 그물망을 그리는 데서 끝난다. 여기서 MediaPipe는 ①뿐이고 핵심은 ②~④(점 → 숫자 → 시간 축 판정 → 통계)와 정답 데이터로 한 정량 평가.

### 3-1. 현재 코드 요약 (사용자가 손코딩, 동작 확인됨)
- `main.py`: `python main.py [--source 경로|0] [--no-show] [--fps 25] [--delay ms] [--plot]` — 인자 없으면 터미널 메뉴, 화면 표시 기본, fps 자동 측정(`measure_fps`, avi 헤더 오류는 못 잡음 → talking.avi 는 `--fps 25`)
  - 함수: `parse_args()`, `open_source(source)`, `main()`. 루프에서 `det.detect(frame, ts_ms)` → `openness(out)` → 눈 점·EAR 글자 그리기, `ears` 리스트(얼굴 없으면 `np.nan`)
  - `ts_ms = int(n * 1000 / fps)` (n 증가 전, 첫 프레임 0ms). `fps = args.fps or src_fps or 30.0`
  - `--show` 중 `space` 일시정지, 정지 중 아무 키 = 한 프레임 넘기기, `q` 종료
  - 끝나면 처리 FPS, EAR 평균/최소/최대, 얼굴 못 찾은 프레임 수 출력. `--plot` 이면 `outputs/ear_plot.png`
- `src/face_eye.py`: `FaceEyeDetector()` (VIDEO 모드, num_faces=1, blendshapes on), `.detect(frame_bgr, timestamp_ms)` → `None` 또는 `{"right": (6,2) float32 px, "left": (6,2), "blend": {"eyeBlinkLeft", "eyeBlinkRight"}}`, `.close()`
  - 6점 인덱스 (p1 눈꼬리, p2·p3 위, p4 반대쪽 눈꼬리, p5·p6 아래): right `[33,160,158,133,153,144]`, left `[362,385,387,263,373,380]` — 그림으로 순서 확인함 (`docs/figures/face_eye_points.png`). 두 눈은 거울 대칭(right는 p1이 바깥, left는 p1이 안쪽), p2–p6·p3–p5가 위아래로 마주봄
  - 단독 테스트: 첫 프레임 두 눈 영역 4배 확대 + 점 번호 → `outputs/face_eye_test.png`
- `src/openness.py`: `ear(eye)` → float, `openness(eyes)` → `(ear_r, ear_l, 평균)`. 단독 테스트에 평균 검증 줄 있음
- `src/blink.py`: `BlinkDetector(fps, base_sec=10, warmup_sec=3, k_close=0.75, k_open=0.85, max_close_sec=0.5)` (기본값은 아직 v1), `.update(n, ear)` → 깜빡임이 끝난 프레임이면 `{start, end, min_ear, base, ratio}` dict, 아니면 `None`. 상태 OPEN/CLOSED/WAIT, `events`, `n_long`(길어서 버림), `n_lost`(얼굴 놓쳐 취소). 단독 테스트 `python -m src.blink`
- `eval/eval_dataset.py`: `load_tag`, `compute_ears`(EAR 캐시 `outputs/ear_cache/<영상>.npy`, `face_eye`·`openness` 고치면 `--recompute`), `detect_blinks`, `match_events`(구간 겹침 1:1). `python -m eval.eval_dataset [--video] [--fps] [--k_close] [--k_open] [--max_close]`
- `eval/sweep.py`: k_open × max_close 25조합 → 표·CSV·그림. `eval/eval_eyeblink8.py`: 8개 영상 v1/v2 비교 (영상별 fps는 `.txt`, 라벨 범위 밖 검출 제외)
- 아직 사용 안 하는 인자: `--save` (결과 영상 저장, CLAUDE.md 요구사항 — 나중에 추가)

## 4. 결정 사항

| ID | 주제 | 상태 | 결정 내용 / 후보 |
|---|---|---|---|
| D0 | 얼굴·눈 위치 | ✅ | MediaPipe FaceLandmarker (Tasks API) |
| D1 | 개방도 숫자 | ✅ | 1단계 EAR 직접 계산 (두 눈 평균). 2단계 눈 영역 CNN 추가 비교. 블렌드셰이프는 **비교용 기준선**만 |
| D2 | 깜빡임 1회 판정 | ✅ **v4** = k_close 0.75 / k_open 0.80 / 최대 0.7초 + 닫힘 속도 ≥ 1.5(v3) + 연속 깜빡임 분할 `split_rise=0.25`(v4). `main.py` `BLINK_PARAMS`에 반영. 근거 `results.md` 1-1~1-6 |
| D3 | 불완전 깜빡임 기준 | 🟡 **후보 X = 35%** (GRID 7명, 4명으로 고르고 3명으로 검증 일치율 0.985, `results.md` 2절. Claude 라벨 — 사람 라벨·연출 촬영으로 재확인 전) | "깜빡임 중 EAR 최솟값 ≥ 기준값의 X%면 불완전". **GRID에 자연스러운 불완전 깜빡임이 있음** (s1: 눈꺼풀이 0.2초 안에 내려왔다 올라가는데 눈동자 아래가 보임, EAR 최소 ≈ 기준의 32~54%). 라벨에 `i` 키로 완전/불완전 표시 → 두 그룹 깊이 분포로 X 결정 |
| D4 | 알림 조건 | ✅ 최근 5분, 분당 8회 미만 또는 평소의 0.6배 미만 / 불완전 20% 이상 또는 평소 + 15%p. 처음 2분은 평소 값 측정, 알림 뒤 60초 쉼 (`src/alert.py`, 근거 `references.md` 3절). **진단 표현 금지** |
| D5 | 화면 구성 | ⬜ | OpenCV 창 vs PyQt(6장) |
| D6 | CNN 데이터·입력 | ⬜ | MRL Eye(적외선), CEW 후보 |
| D7 | 비교 실험 | ⬜ | EAR 규칙 vs CNN vs 블렌드셰이프 / Talking Face·Eyeblink8 vs 내 영상 / 정밀도·재현율·분당 오차·FPS |

### 4-1. D2 판단 근거 (지금까지 관찰)
- Talking Face EAR(두 눈 평균): 뜬 눈 **0.25~0.33**, 깜빡임 골짜기 바닥 대부분 **0.02~0.10**, 전체 평균 0.276 / 최소 0.011 / 최대 0.358 (`docs/figures/ear_plot_fixed.png`). 0~12초 구간에 0.15~0.25 로 내려간 완만한 구간 있음 (시선 아래? 확인 필요)
- EAR은 완전히 감아도 0이 안 됨 (위·아래 눈꺼풀 점의 x가 어긋나 있음) → 임계값 필요
- EAR 절대값은 사람(눈 모양)마다 다름 → **기준값(평소 EAR) 대비 비율**로 정하는 것이 원칙
- 후보 설계: 기준값 = 처음 N초 EAR 중앙값 / 닫힘 진입 `EAR < 기준값×k_close` / 열림 복귀 `EAR > 기준값×k_open` (히스테리시스, k_open > k_close) / 최소 지속 프레임 / 얼굴 없음(nan)은 판정 보류
- **사용자 아이디어 (2026-11-29):** EAR 구간별 실제 눈 사진을 일렬로 보여 주고 "이 정도면 감은 것"을 사용자가 고르게 하기. 합의된 보완: ① 절대값 대신 기준값 대비 % 구간(100/80/60/40/20%) ② 이미지는 본인 영상 프레임에서 (보정 때 "천천히 감았다 뜨기") ③ 공개 데이터 평가는 자동 기본값, 이 화면은 실사용 모드의 선택 기능. 순서: 먼저 오프라인 갤러리 스크립트(분석·발표용) → 나중에 실행 중 보정 화면
- 블렌드셰이프: 뜬 눈인데 0.14/0.17. **Left/Right가 사람 기준인지 화면 기준인지 아직 미확인**

## 5. 다음 작업과 로드맵 (기능 → 그때 뽑을 발표 자료)

| 순서 | 작업 | 내용 | 이때 남길 발표 자료 |
|---|---|---|---|
| 1 ✅ | `src/blink.py` 상태 머신 | D2를 사용자와 정하고 구현. 깜빡임 이벤트(시작·끝 프레임, 최소 EAR, 깊이=최소/기준값) 리스트 | 상태 머신 그림(열림→닫힘→열림), 임계값 근거 |
| 2 ✅ | `eval/` 정답 비교 | `.tag`에서 깜빡임 구간 읽기 → 검출 이벤트와 구간 겹침으로 매칭 → 정밀도·재현율. Talking Face(61) 먼저, Eyeblink8(408) | **EAR 그래프 + 정답 구간(빨간 띠) 겹친 그림** (가장 효과 큰 그림), 결과표 |
| 3 ✅ | 임계값 스윕 | k_open·최대 닫힘 시간 25조합 (k_close는 Eyeblink8 참고 실험만). 원래 계획: k_close 바꿔 가며 정밀도·재현율 곡선 | "왜 기준값의 X%인가" 근거 그래프 |
| 4 | EAR 갤러리 (`eval/ear_gallery.py`) | 구간별 가장 가까운 프레임의 눈 crop을 가로로 이어 붙임 | "EAR 0.2는 이 정도 감은 눈" 그림 |
| 5 | `main.py` 연결 | 분당 횟수, 최근 N분 통계, 알림 문구, `--save` | 시연 화면 캡처 |
| 6 | `src/ui.py` | 실시간 EAR 그래프(최근 몇 초), 알림 | 시연 영상 |
| 7 | 불완전 깜빡임 (D3) | 깊이 비율로 판정. 정답은 **직접 반만 감는 연출 촬영** | 완전/불완전 깜빡임 EAR 비교 그림 |
| 8 | 내 영상 | 휴대폰/웹캠 1분 녹화 + 직접 센 횟수 → 1단계 완료 기준 | 공개 데이터 vs 내 영상 표 |
| 9 (2단계) | CNN, 비교 실험 | `train/`, 규칙 vs CNN vs 블렌드셰이프, fps별 검출률(프레임 건너뛰기) | 비교표, 처리 시간 분해(읽기/MediaPipe/EAR/그리기 ms) |

- **다음 (2026-12-07 기준):** 사용자가 바빠 Claude가 대신 진행 중. **사용자 팔로업은 `docs/followup.md`**.
  - 완료(12-07): **CNN(2단계 9·10)** — 눈 패치 CNN(`src/eye_patch.py`, `train/make_eye_crops.py`, `train/train_eye_cnn.py`, `models/eye_cnn.keras`), 규칙 vs CNN 비교(`eval/eval_cnn.py`, results 1-7). 결론: 성능 비슷, CNN은 아래 보기·고개 숙임에 약함 → 기본은 규칙 방식.
  - 12-07: 집 PC `Documents\Blink_Project`를 최신으로 맞춤 (로컬 변경은 stash 백업, 모두 GitHub에 있는 내용).
  1. **Windows 실행 확인** (`main.py --fps 25 --show`, 한글 패널, `m` 키) — 사용자 확인 대기
  2. 웹캠: `main.py`에 `--backend`·자동 재시도 추가 완료(12-08). 노트북 웹캠으로 실행 확인 필요
  3. 내 영상: 평소 1분 + 반만 감기 30초 (+ 화면 집중 5분) → 1단계 완료 기준, X 독립 검증, 알림 시연, **내 영상에서도 규칙 vs CNN** (results 1절 표 빈칸)
  4. (선택) `main.py --cnn`: 화면에 CNN 감음 확률을 같이 표시해 시연에서 비교
  5. 발표 자료, README·제출 정리
- 이전 메모 (2026-12-01 기준): ① D2 v2 확정 → `src/blink.py`·`eval/eval_dataset.py` 기본값을 v2로 변경 ② 방향 선택 — **B. 1단계 마무리(5·6번: `main.py` 연결, `ui.py`, 웹캠 확인)를 먼저 하는 것을 추천**, 시간이 남으면 A. 오검출 줄이기(Eyeblink8 잘못 잡음 28건 = 얕은 EAR 하락. 2026-12-01 분석: 고개 각도는 구분 못 함, **닫히는 속도**가 뚜렷이 구분 → `blink.py`에 속도 조건 추가 후 영상을 나눠 검증, `results.md` 1-3. 교수님 제안 "입력 매개변수 늘리기"와 연결). 얼굴 그물망은 화면 시각화로 넣기로 함(`m` 키 토글), 교수님 미팅 때 확인
- 교수님 제안 (2026-12-01): 입력 매개변수 늘리기, "VCA 같은 성분 검사 모듈" → PCA(교재 9.6 고유 얼굴)로 이해하고 검토 중 (사용자가 교수님께 확인 예정). 후보: 눈 윤곽 점 전체에 PCA → "데이터가 찾은 개방도"를 EAR·블렌드셰이프와 같은 평가 스크립트로 비교 (2단계, CNN 대신 또는 추가)
- EAR 원 논문(Soukupová & Čech 2016)이 Talking Face·Eyeblink8로 결과를 보고함 → `results.md` 4절에 같은 데이터 비교 (수치는 논문에서 확인 후 기입, 추측 금지)
- 이미 확보한 자료: `docs/figures/` (버그 전후 EAR 그래프, 눈 6점 그림, 검출 구간, 정답 vs 검출, 스윕, Eyeblink8 v1/v2), `docs/devlog.md` (★ 우선순위), `docs/results.md` 0~1절 (처리 속도, 정답 매칭, 스윕, Eyeblink8 검증)

## 6. 새 세션에서 Claude에게 보낼 첫 메시지 (예시)

```
이 프로젝트는 다른 PC 세션에서 이어받은 거야.
CLAUDE.md, docs/plan.md(특히 0장 진행 방식), docs/devlog.md, docs/results.md 를 먼저 읽고
1) 현재 상태와 다음 할 일을 5줄로 요약하고
2) data/ 가 없으면 plan.md 2-1, 2-2 대로 셋업을 한 단계씩 진행해줘 (명령 전에 무엇을 왜 하는지 설명).
코드는 0장 규칙대로 전체 파일을 채팅으로 보여 주고 내가 손코딩할게. 커밋·push는 내가 해.
그다음 plan.md 5장의 "다음" 항목으로 넘어가자.
```

## 7. 막혔던 문제

→ `docs/devlog.md` 로 옮김 (발표 우선순위 ★ 표시 포함). 새로 해결한 문제는 거기에 한 줄씩 추가.

## 8. 변경 이력

- 2026-11-18: 프로젝트 압축 해제, Docker 환경, 서버 git 저장소
- 2026-11-28: GitHub 연결, Windows 셋업 지시서, 모듈 구성·D1 확정, 이 문서 작성, `main.py` 1차·얼굴 랜드마크 모델 커밋
- 2026-11-28 (Windows): Windows 셋업 완료(uv, Python 3.12.16), 진행 방식 확정(손코딩), `main.py` 사용자가 1단계부터 다시 작성, Talking Face·Eyeblink8 다운로드
- 2026-11-29 (Windows): `face_eye.py`·`openness.py` 완료, `main.py` 3단계(EAR 표시·일시정지·`--fps`·`--plot`), openness 평균식 버그 수정, devlog·results·figures 정리, 진행 방식에 "항상 전체 파일" 추가, 이 문서 전면 개정
- 2026-11-30 (Windows): `src/blink.py` 상태 머신(v1) 손코딩·오타 3건 수정, `eval/eval_dataset.py` 정답 매칭(Talking Face P 1.000 R 0.852), `eval/sweep.py` 25조합 스윕(히스테리시스 효과 FP 0→10 확인, v2 후보), 손코딩 범위를 핵심 로직으로 조정(0-1)
- 2026-12-08 (Claude, 클라우드): `main.py` 기본 입력 웹캠, `--backend`(자동 재시도), 웹캠은 실제 시간 기준, `--record`(원본 저장 + b 키 깜빡임 표시 csv)
- 2026-12-08 (Claude, 클라우드): BlinkLinMulT 3개 모델과 비교(results 1-8), `eval/eval_blinklinmult.py`, references 추가
- 2026-12-07 (Claude, 클라우드): 눈 패치 CNN 학습·평가(results 1-7), `src/eye_patch.py`, `train/`, `eval/eval_cnn.py`, `models/eye_cnn.keras`, 그림 `cnn_examples.png`
- 2026-12-05 밤 (Claude, 클라우드): `src/alert.py`(D4), `src/ui.py`(패널·그물망·한글), `main.py` 화면 연결·`--save/--alert_window/--mesh`, `face_eye.py`에 478점 반환·중복 import 정리, 사람별 자동 보정 실험(채택 안 함), requirements에 pillow
- 2026-12-05 저녁 (Claude, 클라우드): v4 연속 깜빡임 분할(`split_rise`, `_finish()` 분리), `eval/eval_grid.py`, 라벨 오류 5건 수정, results 1-6, devlog, 발표 그림 3종, s7 안경 표기 수정
- 2026-12-05 (Claude, 클라우드): 불완전 판정·비율·화면 표시, main.py v3 반영, `docs/followup.md`
- 2026-12-04 밤 (Claude, 클라우드): GRID 6명(s2, s5, s7, s8, s9, s11) 라벨, 7명 평가(results 1-5), D3 후보 35%(화자 단위 검증), devlog 2건, 그림 `grid_blink_depth_by_talker.png`
- 2026-12-04 (Claude, 클라우드): s1 라벨 2차 보정(불완전 13건 복원, 연속 깜빡임 분할), `label_grid.py` 완전/불완전 버전, results 1-4·2절, devlog 2건, 그림 `grid_s1_blink_depth.png`
- 2026-12-02~03 (Windows): `src/blink.py` v3(`min_speed`)·`fixed_base` 옵션, `src/stats.py`(분당 횟수), `main.py` BlinkDetector·통계 연결, GRID 9명 다운로드·`eval/grid_ear.py`(클립별 EAR 캐시)·`eval/label_grid.py`(반자동 라벨링), s1 1차 라벨. 결정: GRID는 클립 단위 + 고정 기준값, 사람 단위 분할, 불완전 깜빡임도 라벨링
- 2026-12-01 (Windows): `eval/eval_eyeblink8.py` Eyeblink8 검증(v1 F1 0.852 → v2 0.910, 잘못 잡음 11 → 28 = 얕은 EAR 하락), 교수님 제안(입력 매개변수·성분 분석) 기록, results·devlog를 Claude가 작성하기로 함(0-3)
