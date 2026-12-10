# 팔로업 노트 — Claude가 대신 진행한 작업

사용자가 바빠서 Claude가 대신 진행한 작업을 모아 둔 문서. **발표에서 코드를 직접 설명해야 하므로** 시간 날 때 위에서부터 읽고, 각 항목의 "확인" 명령을 직접 돌려 본다. 다 이해하면 해당 항목에 체크.

---

## 1. GRID 라벨링·평가 (2026-12-04) — 코드 변경 없음, 데이터·문서만

- [ ] `docs/results.md` 1-4절(s1), 1-5절(7명), 2절(불완전 기준 X) 읽기
- [ ] `docs/figures/grid_blink_depth_by_talker.png` 보기 — 사람마다 완전/불완전 경계가 다름
- [ ] (선택) 노란 띠(불완전)만 훑어 검토: GRID 영상을 `data/grid/raw/sN/sN/`에 두고 `uv run python -m eval.grid_ear --talkers sN` → `uv run python -m eval.label_grid sN`
- 발표에서 받을 질문과 답:
  - "정답 라벨은 누가?" → s1은 직접 1차 라벨링 + AI 보정, 나머지 6명은 AI가 확대 사진을 보고 판정. 그래서 7명 F1 0.974는 낙관적이고 사람이 본 s1의 0.899가 현실적.
  - "X=35%는 어떻게?" → 화자 4명으로 고르고 나머지 3명으로 검증(일치율 0.985). 고른 데이터로 채점하지 않으려고 사람 단위로 나눔.

## 2. 불완전 깜빡임 판정 + 비율 (2026-12-05) — 코드 변경

### 바뀐 파일
| 파일 | 변경 |
|---|---|
| `src/blink.py` | `__init__`에 `k_incomplete=0.35`, 이벤트에 `"incomplete": True/False`, `self.n_incomplete` 카운트, 단독 테스트 출력에 불완전 개수 |
| `src/stats.py` | `add(t, ratio, incomplete=False)`, `incomplete_ratio(now)` 추가, 오래된 기록 버리기를 `_trim()`으로 분리, `total_incomplete` |
| `main.py` | `BLINK_PARAMS`에 `"min_speed": 1.5` (v3), 통계에 불완전 전달, 화면 `incomplete NN%`, 끝날 때 불완전 요약 |

### 핵심 개념 (발표에서 설명할 것)
- 불완전 판정은 **한 줄**: `ratio = 최소 EAR / 기준값`, `incomplete = ratio >= 0.35`. 깜빡임이 끝나는 순간(다시 눈을 뜬 프레임)에 판정.
- 0.35를 매개변수로 뺀 이유: 사람마다 경계가 0.30~0.40으로 달라서, 나중에 사람별 보정을 붙이거나 X를 바꿔 실험하기 쉽게.
- 불완전 비율 = 최근 60초 깜빡임 중 불완전인 것의 비율. **5회 미만이면 None**(화면 `--`) — 1/2 = 50%처럼 크게 흔들리기 때문.
- 기본값이 있어서 기존 코드(`eval_*.py`, `label_grid.py`)는 수정 없이 그대로 동작.

### Python 문법 포인트 (C와 비교)
- `incomplete = ratio >= self.k_incomplete` → C의 `int incomplete = (ratio >= k);`
- `def _trim(self, ...)` → 이름 앞 `_` 는 "클래스 안에서만 쓰는 함수"라는 관례 (C의 파일 내부 `static` 함수와 비슷한 의도)
- `for _, _, inc in self.recent` → 튜플 3개 값 중 앞의 둘은 안 쓰므로 `_`로 받고 버림
- `sum(1 for ... if inc)` → C의 `for (...) if (inc) cnt++;`
- `add(..., incomplete=False)` → 기본값 인자. 예전처럼 `add(t, ratio)`로 불러도 됨
- `max(stats.total, 1)` → 0으로 나누기 방지

### 확인 (Claude가 클라우드에서 돌린 결과와 같아야 함)
```
uv run python -m src.stats
```
```
now   5s | 창 안 2회 | 분당 측정 중 | 불완전 측정 중 | 전체 2 (불완전 1)
now  30s | 창 안 4회 | 분당 8.0 | 불완전 25% | 전체 4 (불완전 1)
now  60s | 창 안 5회 | 분당 5.0 | 불완전 40% | 전체 5 (불완전 2)
now  95s | 창 안 3회 | 분당 3.0 | 불완전 67% | 전체 8 (불완전 4)
now 130s | 창 안 2회 | 분당 2.0 | 불완전 측정 중 | 전체 8 (불완전 4)
```
- 손계산: 95초 → 최근 60초(35~95초) 안에 61초(불완전), 70초(완전), 95초(불완전) → 2/3 = 67%

```
uv run python -m src.blink              # 검출 52회는 그대로, 마지막 줄 "불완전(≥ 0.35) 3회 = 6%"
uv run python main.py --fps 25          # 끝에 "불완전 N회 (NN%, 기준 ≥ 0.35)" 줄
uv run python main.py --fps 25 --show   # 화면 셋째 줄에 incomplete NN% 표시
```
- v3(속도 필터)를 켰으므로 talking.avi 깜빡임 수는 예전(55회)과 같거나 조금 적을 수 있음
- Claude 클라우드 확인: GRID s1 클립 10개(30초)를 이어 붙인 영상 → 깜빡임 14회, 불완전 1회, 평균 74.8 FPS
- GRID 7명 라벨로 `incomplete` 플래그 확인: 맞힌 깜빡임 388개 중 97.7% 일치 (results.md 2절과 같은 값)

### 변형 문제 (직접 해 보기)
- [ ] `src/blink.py` 단독 테스트에서 `BlinkDetector(FPS, k_incomplete=0.30)`, `0.40`으로 바꿔 돌려 보기 → 불완전 개수가 어떻게 바뀌나? ("왜 35%?" 질문 대비)
- [ ] `BlinkStats(window_sec=300)`으로 바꾸면 화면의 불완전 %가 덜 흔들리는가? (D4 알림을 5분 기준으로 하자는 근거)

## 3. v4 연속 깜빡임 분할 (2026-12-05 저녁) — 코드 변경

### 바뀐 파일
| 파일 | 변경 |
|---|---|
| `src/blink.py` | `split_rise=None` 인자, `self.peak`·`self.peak_n`(최솟값 이후 다시 뜬 최고값), `self.n_split`. **깜빡임 확정 코드를 `_finish(end)` 함수로 분리** (다시 떴을 때와 나눌 때 둘 다 씀) |
| `main.py` | `BLINK_PARAMS`에 `"split_rise": 0.25` |
| `eval/eval_grid.py` (새 파일) | GRID 라벨로 v2/v3/v4 비교 |
| `labels/grid/s1.json`, `s5.json` | 연속 깜빡임 5건을 2번으로 나눔 (라벨 오류 수정) |

### 핵심 개념
- 문제: 0.7초 안에 2~3번 연달아 깜빡이면, 사이에 눈이 덜 떠져서(기준의 0.5~0.77배) "다시 뜸" 기준 0.80을 못 넘음 → 긴 감음 1번으로 보이고 0.7초 초과로 **통째로 버려짐**.
- 해결: CLOSED 상태에서 최솟값 이후 가장 많이 다시 뜬 값(`peak`)을 기억. **(peak − 최솟값)과 (peak − 지금 값)이 둘 다 기준의 0.25배 이상**이면 "눈을 꽤 떴다가 다시 꽤 감았다" → peak 위치에서 앞 깜빡임을 확정하고 새 깜빡임 시작.
- 왜 두 조건 모두?: 반등만 보면(1차 시도) 반등 직후 바로 다시 '닫힘'이 시작돼 한 깜빡임이 여러 조각 → 잘못 잡음 3 → 39~55건. 다시 내려가는 것까지 확인해야 진짜 두 번째 깜빡임.
- `split_rise=None`이면 v3와 완전히 같은 결과 (GRID 840개 조합에서 확인) → 기존 평가 스크립트에 영향 없음.
- 0.25는 화자 4명(s1 s2 s5 s7)으로 고르고 3명(s8 s9 s11)으로 확인. Eyeblink8·Talking Face는 변화 없음 = 다른 데이터를 망가뜨리지 않음.

### Python 문법 포인트
- `def _finish(self, end):` — 같은 코드가 두 곳에서 필요해서 함수로 뺌 (C에서 중복 코드를 static 함수로 빼는 것과 같음)
- `self.min_ear, self.min_n = ear, n` — 두 변수에 한 줄로 대입 (튜플 대입). C의 `a = x; b = y;`
- `elif ear > self.peak:` — 새 최솟값이 아닐 때만 peak 갱신. 새 최솟값이면 peak도 그 값으로 리셋

### 확인
```
uv run python -m src.blink            # 52회 그대로 (split_rise 기본값 None), 마지막 줄 "불완전(≥ 0.35) 3회 = 6%"
uv run python -m eval.eval_grid       # GRID EAR 캐시·라벨 필요 (s1만 있어도 됨)
```
- `eval_grid` 기대값 (s1): v3 `TP 76 FN 19 FP 2` → v4 `TP 94 FN 1 FP 3`
- 전체 7명: v3 F1 0.968 → v4 0.993

### 발표 자료 (`docs/figures/slides/`)
- `burst_before_after.png` — 얼굴 프레임 7장 + v3(전부 버려짐) / v4(3번) EAR 그래프. "어려웠던 점 ①"
- `burst_s1_bgin3a_slow4x.gif` — 같은 장면 4배 느리게, BLINK 1/2/3 표시
- `per_person_threshold.png` — s7(0.10)과 s9(0.33)의 "완전히 감음", 불완전 예시. "어려웠던 점 ②"
- `../grid_blink_depth_by_talker.png` — 7명 깊이 분포 (s5·s7·s9 안경 — 이전 버전의 "s5·s9" 표기 오류 수정)
- GRID는 CC BY 4.0 → 슬라이드에 출처 표기: "The Grid audio-visual speech corpus (Cooke et al.), Zenodo 3625687, CC BY 4.0"

### 발표 때 받을 질문
- "라벨을 고친 건 결과를 보고 한 것 아닌가?" → 맞음. v4가 찾은 5건을 확대 프레임으로 다시 보니 사이에 눈동자가 다시 보여서 고쳤고, `results.md` 1-6에 그렇게 적어 둠. 고치기 전 라벨로도 s1 재현율 0.835 → 0.989.

## 4. 휴식 알림(D4) + 화면(ui) + 사람별 보정 실험 (2026-12-05 밤) — 코드 변경

### 바뀐 파일
| 파일 | 변경 |
|---|---|
| `src/alert.py` (새 파일) | `RestAlert`: 최근 5분 통계로 알림 문구 결정 (참고값 + 내 평소 값) |
| `src/ui.py` (새 파일) | `Dashboard`(아래 패널: 그래프·수치·알림 띠), `draw_face`(눈 점 + `m` 키 그물망), `put_texts`(PIL로 한글) |
| `src/face_eye.py` | 결과에 `"all"`(478점) 추가 (그물망용), 중복 import 정리 |
| `main.py` | 화면 그리기를 `ui.py`로 옮김, 알림 연결, 인자 `--save 경로`, `--alert_window 초`, `--mesh`, `m` 키 |
| `requirements.txt` | `pillow` 추가 (한글 글자) |

### 핵심 개념
- **알림 규칙 (D4)** — 최근 5분 기준으로 둘 중 하나라도 맞으면 "잠시 눈을 쉬세요":
  - 분당 깜빡임이 **8회 미만** 또는 **내 평소 값의 0.6배 미만**
  - 불완전 비율이 **20% 이상** 또는 **내 평소 값 + 15%p 이상**
  - 참고값(8회, 20%) 근거는 `references.md` 3절, 사람마다 다르니 "평소 대비"도 같이 봄
  - 처음 2분은 평소 값을 재는 시간이라 알리지 않음 (처음 30초 깜빡임 2회만으로 알림이 떴던 문제를 이렇게 고침)
  - 알림 뒤 60초는 다시 안 알림 (계속 뜨면 방해)
- **화면**: 영상 아래 패널에 최근 10초 EAR/기준값 그래프. 빨강 선 = 닫힘 기준 0.75, 초록 = 열림 0.80, 주황 = 불완전 기준 0.35. 깜빡임이 끝나면 아래에 점(파랑 완전, 주황 불완전).
- **한글**: `cv.putText`는 한글을 못 그림 → PIL(`ImageDraw.text`)로 그리고 다시 OpenCV 배열로. 프레임마다 한 번만 변환해서 속도 유지 (75 → 46 FPS, 실시간 충분).
- **사람별 자동 보정은 효과가 없었음**: 짧은 보정 구간의 자연 깜빡임으로 X를 사람마다 정하면 오히려 나빠짐(0.985 → 0.934~0.963). 그래서 고정 X=0.35 유지. 발표에서 "시도했지만 개선 안 됨 → 이유 → 다음 방법(시킨 동작 보정)"으로 설명.

### Python 문법 포인트
- `self.personal = (rate, inc)` / `p_rate, p_inc = self.personal` — 튜플로 묶었다가 풀기
- `ImageFont.truetype(경로, 크기)`를 매번 열면 느림 → `_fonts` dict에 크기별로 한 번만 저장 (캐시)
- `img[:] = ...` — 새 배열을 만드는 게 아니라 원래 배열 내용을 덮어씀 (C에서 memcpy로 같은 버퍼에 쓰는 것과 비슷)
- `{**V2, "min_speed": 1.5}` (eval_grid.py) — dict 복사 + 항목 추가
- `cv.VideoWriter(..., (가로, 세로))` — `shape`는 (세로, 가로)라 순서를 바꿔 넣음

### 확인
```
git pull
uv pip install -r requirements.txt
uv run python -m src.alert                       # 60s에 평소 (21.0, 0.14), 82s부터 알림, 알림 횟수 4
uv run python main.py --fps 25 --show            # 아래 패널·한글, m 키로 그물망
uv run python main.py --fps 25 --save outputs/demo.mp4 --alert_window 60
```
- Talking Face 기대 출력 마지막 줄: `불완전 3회 (5%, 기준 ≥ 0.35) | 연속 깜빡임 분할 0회 | 휴식 알림 0회` (평소 수준이라 알림 없음이 정상)
- 화면 예시: `docs/figures/slides/ui_screen_talkingface.png`(실제), `ui_example_alert_mesh.png`(알림·그물망 예시, 수치는 예시 값)

## 5. CNN — 규칙(EAR) vs CNN (2026-12-07) — 새 파일

### 새 파일
| 파일 | 하는 일 |
|---|---|
| `src/eye_patch.py` | 눈 점 6개 → 32×32 흑백 눈 사진 (실시간에서도 같은 함수 사용) |
| `train/make_eye_crops.py` | 영상의 모든 프레임에서 두 눈 사진 + EAR 저장 (`outputs/eye_crops/`) |
| `train/train_eye_cnn.py` | Eyeblink8 라벨로 CNN 학습 → `models/eye_cnn.keras` |
| `eval/eval_cnn.py` | 처음 보는 사람(Talking Face, GRID)에서 EAR vs CNN 비교 |

### 핵심 개념 (발표에서 설명할 것)
- **입력 만들기 (교재 3장 연결)**: 두 눈꼬리 가운데를 중심으로 눈 너비 × 1.6 정사각형을 자르고 → 흑백 → 32×32 → **히스토그램 평활화**(`cv.equalizeHist`, 조명 차이 줄이기). 왼눈은 좌우 반전해서 오른눈처럼 만들어 한 모델로 처리.
- **모델 (교재 8장, cnn_base 구조 확장)**: Conv(32)→Pool→Conv(64)→Pool→Conv(128)→Pool→Dense(128)→Dropout(0.5)→sigmoid(감았을 확률). 32 → 16 → 8 → 4로 줄어듦.
- **데이터**: Eyeblink8 정답 파일에 프레임마다 사람이 표시한 "두 눈 완전히 감김(C)"을 감음, 깜빡임에서 3프레임 이상 떨어진 프레임을 뜸으로 씀. 뜸이 훨씬 많아서 감음의 3배만 뽑음(불균형 완화).
- **공정한 비교**: 학습은 Eyeblink8만, 평가는 **한 번도 안 본 사람**(Talking Face, GRID 7명). 깜빡임 검출은 같은 상태 머신에 EAR 대신 CNN 출력만 바꿔 넣음.
- **결과**: 프레임 단위 균형 정확도 0.994(EAR) vs 0.995(CNN), Talking Face 깜빡임 F1 0.948 vs 0.950 → 거의 같음. GRID에서는 CNN이 잘못 잡음 31건(EAR 3건): 아래를 보거나 고개를 숙여 눈꺼풀이 내려온 사진을 감음으로 봄 (`docs/figures/slides/cnn_examples.png` 아래 줄).
- **왜 기본은 규칙 방식?**: 비슷한 성능에 계산이 가볍고(CNN은 프레임당 +7.8 ms), 불완전 깊이(EAR 비율)를 바로 줌. CNN은 "감았나/안 감았나"만 배워서 "얼마나 감았나"는 모름.
- 발표 질문 대비: "GRID 정답이 EAR 쪽에 유리하지 않나?" → 맞음, 그래서 사람이 만든 공식 라벨(Talking Face, Eyeblink8)에서도 비교했고 거기서는 CNN이 같거나 약간 나음.

### Python/Keras 포인트
- `p[idx].reshape(-1, 32, 32)` — (프레임, 2눈, 32, 32) → (프레임×2, 32, 32): 두 눈을 각각 한 장으로 펼침
- `[..., None]` — 맨 뒤에 채널 축 추가 (N, 32, 32) → (N, 32, 32, 1). Keras Conv2D 입력 모양
- `layers.RandomTranslation`, `RandomContrast` — 학습할 때만 동작, 예측 때는 그대로 통과
- `EarlyStopping(patience=5, restore_best_weights=True)` — 검증 손실이 5에폭 동안 안 좋아지면 멈추고 가장 좋았던 가중치로 되돌림
- `model.predict(x).reshape(-1, 2).mean(axis=1)` — 두 눈의 감음 확률 평균

### 확인 (TensorFlow 필요: `uv pip install tensorflow`, 시간이 걸림)
```
uv run python -m train.make_eye_crops        # Eyeblink8·Talking Face 전체 프레임 → 20분 정도
uv run python -m train.train_eye_cnn         # 학습 몇 분, 검증 정확도 약 0.999
uv run python -m eval.eval_cnn               # 결과 표 (results.md 1-7과 같아야 함)
```
- 학습된 모델 `models/eye_cnn.keras`는 저장소에 있으니 학습을 다시 안 해도 평가만 돌릴 수 있음

## 6. 최신 깜빡임 딥러닝 모델과 비교 (2026-12-08) — 새 파일 `eval/eval_blinklinmult.py`

### 핵심 (발표 "최신 기술 대비 성능" 슬라이드)
- 비교 모델: **BlinkLinMulT** (2023, 트랜스포머 기반 깜빡임 검출, 공개 데이터 7종으로 학습). 공개 가중치 3개(DenseNet121, 트랜스포머 시계열, ConvNeXt v2)를 받아 **우리 데이터에 직접** 돌림.
- 공정하게: 같은 눈 점(MediaPipe) → 모델이 원하는 64×64 컬러 눈 사진 → 감음 확률 → (a) 우리 상태 머신 / (b) 모델 자체 기준으로 깜빡임 → 같은 채점.
- 결과: **모든 모델이 처음 보는 GRID 7명**에서 우리 EAR v4가 F1 0.993으로 가장 높음 (최신 모델 0.956~0.979). Eyeblink8에서는 최신 blinkcnn이 0.934로 우리(0.926)보다 약간 높음. 계산량은 우리가 훨씬 가벼움 (최신 모델은 프레임당 14~23 ms 추가).
- 같이 밝힐 한계: GRID 정답이 EAR에 유리할 수 있음, 최신 모델의 눈 사진 자르기가 원래 학습 조건과 다를 수 있음, 모델별 임계값을 따로 맞추지 않음.
- 예상 질문: "최신 모델보다 좋다고 할 수 있나?" → "처음 보는 사람들(GRID)에서는 더 높았고, 다른 데이터(Eyeblink8)에서는 비슷하거나 조금 낮았다. 대신 계산이 훨씬 가벼워 실시간에 유리하다"까지만 말하기.

### 직접 돌려 보려면 (선택, 오래 걸림)
```
uv pip install "blinklinmult[onnx]"
# https://huggingface.co/fodorad/blink_detection 에서 densenet121-union.onnx, blinklint-union.onnx, blinkcnn.onnx 를 models/ext/ 에
uv run python -m eval.eval_blinklinmult
```
- 눈 사진 추출과 점수 계산 결과는 `outputs/blinklinmult/`에 저장되어 두 번째부터는 빠름. 트랜스포머 모델(blinklint)은 Eyeblink8 전체에 1시간 이상 걸리니 `models/ext/`에서 빼고 돌려도 됨.

## 7. 웹캠 실행 정리 (2026-12-08) — `main.py` 수정

- **인자 없이 실행하면 터미널에서 고름** (12-08 추가):
  ```
  uv run python main.py
  입력을 고르세요
    1) 웹캠
    2) 영상 파일
  번호 [1]: 2
  영상이 있는 폴더 또는 영상 파일 경로 [samples]: data
  찾은 영상 11개
      1) eyeblink8/eyeblink8/1/26122013_223310_cam.avi  (112.1 MB)
      ...
  번호 [1]: 3
  ```
  - 폴더를 넣으면 하위 폴더까지 영상(.mp4 .avi .mpg .mov .mkv .wmv)을 찾아 번호로 보여 줌. 파일 경로를 바로 넣어도 됨 (탐색기에서 복사한 "따옴표"도 자동 제거)
  - 메뉴로 고른 영상은 화면이 자동으로 뜨고 원래 속도로 재생
  - `choose_source()` (main.py 블록 3): `input()` 으로 받고, 잘못 입력하면 `while True` 로 다시 물음. `Path.rglob("*")` = 하위 폴더까지 모든 파일
- 인자를 주면 예전처럼 바로 실행 (메뉴 없음):
  ```
  uv run python main.py                                   # 웹캠
  uv run python main.py --source 1                        # 다른 카메라 (리얼센스 RGB 등)
  uv run python main.py --backend msmf                    # 웹캠이 안 열릴 때 (dshow 도 시도)
  uv run python main.py --source data/talking_face/talkingFace/talking.avi --fps 25
  ```
- **화면 표시가 기본** (12-08): `--show` 를 안 줘도 창이 뜸. 화면 없는 서버에서는 `--no-show`
  (`argparse.BooleanOptionalAction` = `--show`/`--no-show` 두 개를 자동으로 만들어 줌). 깜빡 잊고 서버에서 켜도
  `cv.imshow` 오류를 잡아서 표시만 끄고 계속 처리함.
- **fps 자동 측정** (12-08, `measure_fps()`): 우선순위 `--fps 직접 지정 > 측정값 > 파일 기록값 > 30`. 시작할 때
  `기록 fps 30.0 | 측정 fps 29.7 | 사용 fps 29.7 (측정)` 처럼 출력됨.
  - 영상 파일: 앞 60프레임의 영상 내 시각(`CAP_PROP_POS_MSEC`) 간격의 **중앙값** → fps, 그다음 `CAP_PROP_POS_FRAMES=0`으로 되감기.
    휴대폰 영상(mp4)은 프레임 시각이 실제로 기록돼 있어서 이 방법이 맞음.
  - 웹캠: 30프레임 읽는 데 걸린 실제 시간 → fps. 이 값으로 깜빡임 길이(초) 판정과 `--record` 저장 fps를 맞춤
    (예전엔 드라이버가 알려 준 30으로 저장돼서 다시 볼 때 빨리 재생될 수 있었음).
  - **한계: avi 는 프레임 시각을 헤더 fps로 계산**해서 측정해도 헤더값과 같게 나옴. 그래서 헤더가 틀린
    `talking.avi`(헤더 30, 실제 25)는 측정으로 못 잡음 → 여전히 `--fps 25` 필요 (라벨 시각 간격 0.04s로 확인한 값).
- 웹캠이 안 열리면 기본 방식 → msmf → dshow 순서로 **자동으로 다시 시도**함.
- **웹캠은 실제 흐른 시간으로 계산**: 영상 파일은 프레임 번호 ÷ fps가 곧 시간이지만, 웹캠은 실제 fps가 들쭉날쭉(예: 30이라고 해도 20~25)이라 프레임 번호로 계산하면 분당 횟수가 틀어짐 → `time.perf_counter()`로 흐른 시간을 씀.
- **정답 만들기용 녹화**: `--record samples/me_1min.mp4`
  - 화면 표시 없이 원본 영상을 저장 (나중에 다시 평가할 수 있게)
  - 녹화 중 깜빡일 때마다 **b 키** → `samples/me_1min.blinks.csv`에 (프레임, 초) 기록 = 직접 센 정답
  - 1단계 완료 기준("1분 동안 직접 센 횟수와 거의 일치")을 이걸로 확인
- 남은 하드코딩 경로는 `src/blink.py`, `src/face_eye.py`의 **단독 테스트**(`if __name__ == "__main__":` 아래)뿐 — 테스트용 고정 영상이라 그대로 둠.
- 참고: 녹화 파일은 시작 때 측정한 웹캠 fps로 저장됨. 처리(얼굴 찾기)가 그보다 느리면 프레임이 빠질 수 있으니 끝날 때 출력되는 평균 FPS가 측정 fps와 비슷한지 확인.

## 7-1. 웹캠 측정 흐름: 시작 버튼·얼굴 가이드·일시정지·분석 화면 (2026-12-08) — `src/session.py` 새로 만듦

```
대기 ─[감지 시작/S]→ 얼굴 맞추기 ─(초록 1초 유지)→ 감지 (처음 3초 = 보정)
                        ↑                              │
                        └── 얼굴 1초 이상 놓침 = 일시정지 ┘
감지 ─[감지 종료/E]→ 분석 화면 (outputs/report_날짜.png, .csv)
```
- 화면 예시: `docs/figures/slides/ui_guide_pause_resume.png`(일시정지 후 가이드가 초록으로 바뀐 순간), `ui_report_example.png`(분석 화면)
- **`Session` 클래스 = 화면 상태 머신** (깜빡임 상태 머신 `BlinkDetector` 와 같은 구조: `phase` 문자열 + `update()` 에서 if 로 전이)
  - `update(out, now, w, h)` → `{"feed": 이번 프레임을 판정에 넣을지, "recal": 판정기를 새로 만들지}`
  - `t_act` = 실제 감지 시간. 대기·얼굴 맞추기·일시정지 동안은 안 늘어남 → **분당 횟수가 자리 비운 시간 때문에 낮아지지 않음**
  - 0.5~1초 이하로 놓친 것(깜빡임, 순간 고개 돌림)은 일시정지하지 않고 nan 으로 판정기에 넣음 (기존 처리)
  - 30초 넘게 비웠다 돌아오면 기준값 다시 측정(`recal`), 그보다 짧으면 이어서
- **얼굴 가이드 판정** `check_face()`: 478점의 바깥 사각형으로 (1) 크기 = 얼굴 높이 ÷ 타원 높이 0.65~1.05, (2) 중심이 타원 중심에서 가로 ±25%·세로 ±30% 안, (3) 정면 = 두 눈 높이 차 ÷ 눈 사이 거리 < 0.12, 코끝이 두 눈 가운데서 벗어난 정도 < 0.18. 어긋나면 "조금 더 가까이", "왼쪽으로" 같은 안내 문구
  - 웹캠 화면은 `cv.flip(frame, 1)` 로 **거울처럼 뒤집어** 보여 줌 → 안내 방향 = 사용자가 움직일 방향. EAR 은 좌우 평균이라 뒤집어도 같음. `--record` 는 뒤집기 전 원본 저장
- **버튼**: 윈도우용 OpenCV 는 `cv.createButton`(Qt 빌드 전용)이 없어서 **버튼을 직접 그리고** `cv.setMouseCallback` 으로 클릭 좌표가 사각형 안인지 검사. 키(S/E/H)와 버튼은 `sess.command()` 하나로 처리
- **판정 fps 를 실제 루프 속도로**: 얼굴 맞추는 동안 최근 30프레임 시각으로 실제 처리 속도(화면 그리기 포함)를 재서, 감지 시작 때 그 fps 로 `BlinkDetector` 를 만듦 (예: 카메라 30fps 라도 처리가 16fps 면 16으로 판정 → 0.7초 길이 제한 등이 정확). 시작할 때 `감지 시작 (실제 처리 16.2 fps 로 판정)` 출력
- 영상 파일은 처음부터 감지, 일시정지 없음, 끝나면 분석 화면 (버튼 줄에 "분석 보기 (E)")
- Q = 분석 없이 끝, 창 X 버튼도 Q 와 같음
- **확인한 것** (클라우드, 화면 함수를 가짜로 바꾼 시뮬레이션: talking.avi 를 웹캠처럼 넣고 중간 2.8초를 검은 화면으로): 시작 버튼 클릭 → 가이드·안내 → 초록 1초 → 보정 막대 → 감지 → 검은 화면에서 일시정지(1회) → 가이드 다시 맞추면 이어서 → E → 분석 이미지·csv 저장. 영상 파일 모드 talking.avi(`--fps 25`) 결과는 바꾸기 전과 같음 (55회, 불완전 3회)
- **노트북에서 확인할 것**: 가이드 기준(크기·위치)이 실제 웹캠 자세에 너무 엄격하거나 느슨하면 `check_face()` 의 숫자(0.65, 1.05, 0.25, 0.3, 0.12, 0.18)를 조절

## 7-2. 웹캠 처리 속도 개선 (2026-12-08) — `src/camera.py` 새로 만듦

- **읽기 스레드 `CamReader`**: `cap.read()` 는 카메라가 다음 프레임을 줄 때까지 기다림(30fps → 최대 33ms). 예전엔 "기다림 + 얼굴 찾기 + 그리기"가 **더해져서** 느렸음. 읽기를 다른 스레드에서 계속 하고 메인은 최신 프레임만 가져가면 속도 = **둘 중 느린 쪽**.
  - 처리가 못 따라가면 밀린 프레임은 버림(실시간 우선). 끝날 때 `버린 카메라 프레임 N개` 출력
  - C 로 치면 pthread + mutex 로 보호하는 "최신 프레임" 변수 하나. `threading.Event` = 새 프레임 왔다는 신호
  - 시뮬레이션(30fps 카메라 흉내): 처리 33.6ms/프레임 = **29.8 fps** (카메라 속도까지 나옴. 순서대로 하면 약 20 fps)
- **웹캠 설정 `setup_webcam()`**: 640x480, 30fps, MJPG 요청 + 드라이버 버퍼 1장. 고해상도(1280x720)로 열리면 변환·그리기가 느려지고, MJPG 가 아니면 USB 대역폭 때문에 fps 가 떨어지는 카메라가 있음. 지원 안 하는 값은 카메라가 무시 → 실제 값 출력
- **blendshape 끔**: `FaceEyeDetector(blendshapes=False)`. main 에선 안 쓰는 52개 표정 점수 계산을 뺌 (컨테이너 10.3 → 8.5 ms). 평가 스크립트는 기본값(켬) 그대로
- **한글 글자 그리기**: `put_texts` 가 이미지 전체 대신 글자가 있는 사각형만 PIL 로 변환
- **화면의 "처리 FPS" = 최근 30프레임 기준** (예전엔 시작부터 평균이라 느리게 변함)
- **원인 찾기**: 끝날 때 `단계별 평균 ms: read | detect | draw | show` 출력
  - `read` 가 큼 → **카메라 자체가 느림**. 노트북 웹캠은 **어두우면 노출 시간을 늘리려고 15fps 로 떨어짐** → 조명을 밝게 (코드로는 못 고침)
  - `detect` 가 큼 → CPU 가 느림 (MediaPipe). 노트북 전원 연결·고성능 모드
  - `draw`/`show` 가 큼 → 화면 그리기. `m`(그물망) 끄기

- **영상 재생 속도 맞추기** (12-08 저녁): 노트북 결과 `read 0.5 | detect 4.5 | draw 2.4 | show 39.2` → 실제 처리는 7.4ms(약 135fps 가능)이고 show 39ms 는 대부분 `waitKey(33)` 으로 **일부러 기다린 시간**. 그런데 고정 33ms 를 기다리면 처리 시간 7ms 가 더해져 30fps 영상이 21fps 로 느리게 재생됨 → 이제 **1프레임 시간(1000/fps)에서 이번 프레임 처리에 쓴 시간을 뺀 만큼만** 기다림 (`realtime`, `t_frame`). 25fps 영상 확인: 25.2fps
  - talking.avi 는 헤더가 30fps 라서(실제 25) 메뉴로 고르면 30으로 판정됨 → 결과가 `--fps 25` 와 조금 다름(불완전 4회 vs 3회). 평가 수치는 `--fps 25` 기준

## 8. 다음 할 일 (plan.md와 같음)
1. Windows에서 실제 실행 확인 (`--show`, 한글, `m` 키)
2. 웹캠 (`CAP_DSHOW` 안 되면 `CAP_MSMF`·기본 백엔드)
3. 내 영상: 평소 1분 + 반만 감기 30초 (+ 화면 집중 5분) → 1단계 완료 기준, X 독립 검증, 알림 시연, 내 영상에서도 규칙 vs CNN
4. 발표 자료, README·제출 정리

## 7-3. 노트북 웹캠 첫 실행 결과와 판정 fps 보정 (2026-12-10)
- 실행 결과: 웹캠 정상(640x480, 측정 31.3fps), 평균 처리 29.8 fps, 단계별 read 11.8 / detect 8.1 / draw 4.2 / show 9.1 ms, 버린 카메라 프레임 64(약 3%), 깜빡임 33회 / 1.17분(분당 28.2), 불완전 7회(21%), 길어서 버림 14회
- 수정: 판정 fps(25.7)가 실제(29.8)보다 낮게 잡힘 → 감지 중 5초마다 다시 맞춤(`set_fps`), 바뀌면 "판정 fps 다시 맞춤" 출력
- 남은 확인: 길어서 버림 14회의 원인(아래를 보거나 시선을 돌린 구간인지), `--record` + b 키로 직접 센 정답과 비교
