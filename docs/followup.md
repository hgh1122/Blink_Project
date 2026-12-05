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
uv run python -m src.blink              # 검출 52회는 그대로, 마지막 줄에 "불완전(≥ 0.35) N회" 추가
uv run python main.py --fps 25          # 끝에 "불완전 N회 (NN%, 기준 ≥ 0.35)" 줄
uv run python main.py --fps 25 --show   # 화면 셋째 줄에 incomplete NN% 표시
```
- v3(속도 필터)를 켰으므로 talking.avi 깜빡임 수는 예전(55회)과 같거나 조금 적을 수 있음
- Claude 클라우드 확인: GRID s1 클립 10개(30초)를 이어 붙인 영상 → 깜빡임 14회, 불완전 1회, 평균 74.8 FPS
- GRID 7명 라벨로 `incomplete` 플래그 확인: 맞힌 깜빡임 388개 중 97.7% 일치 (results.md 2절과 같은 값)

### 변형 문제 (직접 해 보기)
- [ ] `src/blink.py` 단독 테스트에서 `BlinkDetector(FPS, k_incomplete=0.30)`, `0.40`으로 바꿔 돌려 보기 → 불완전 개수가 어떻게 바뀌나? ("왜 35%?" 질문 대비)
- [ ] `BlinkStats(window_sec=300)`으로 바꾸면 화면의 불완전 %가 덜 흔들리는가? (D4 알림을 5분 기준으로 하자는 근거)

## 3. 다음 할 일 (plan.md와 같음)
1. D4 알림 규칙 정하기 (제안: 최근 5분 분당 깜빡임 < 10 또는 불완전 비율 ≥ 30% → "잠시 눈을 쉬세요", 진단 표현 금지)
2. `src/ui.py`: 실시간 EAR 그래프, 수치, 알림, `m` 키 얼굴 그물망
3. 웹캠 (`CAP_DSHOW` → `CAP_MSMF`·기본 백엔드 시도)
4. 내 영상 1분 + 반만 감기 연출 → 1단계 완료 기준 + X=35% 독립 검증
