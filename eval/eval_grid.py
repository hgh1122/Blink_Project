"""GRID 클립 라벨(labels/grid/sN.json)로 깜빡임 검출 평가 (v2 / v3 / v4 비교)
먼저: uv run python -m eval.grid_ear   (EAR 캐시)
실행: uv run python -m eval.eval_grid"""
# ---------- 블록 1: import, 설정 ----------
import json
from pathlib import Path
import numpy as np
from src.blink import BlinkDetector

CACHE = Path("outputs/ear_cache/grid")
LABELS = Path("labels/grid")
FPS = 25.0
V2 = {"k_close": 0.75, "k_open": 0.80, "max_close_sec": 0.7}
SETTINGS = {"v2": V2,
            "v3": {**V2, "min_speed": 1.5},                       # + 닫힘 속도 필터
            "v4": {**V2, "min_speed": 1.5, "split_rise": 0.25}}   # + 연속 깜빡임 분할
TUNE = ["s1", "s2", "s5", "s7"]          # 값을 고를 때 본 화자
TEST = ["s8", "s9", "s11"]               # 확인용 화자 (고를 때 안 봄)


# ---------- 블록 2: 구간 매칭 (eval_dataset.match_events 와 같은 규칙) ----------
def overlaps(a, b):
    return a[0] <= b[1] and b[0] <= a[1]


# ---------- 블록 3: 화자 1명 평가 ----------
def eval_talker(t, params):
    evals = np.load(CACHE / f"{t}_eval.npz")
    calib = np.load(CACHE / f"{t}_calib.npz")
    base = float(np.nanmedian(np.concatenate([calib[k] for k in calib.files])))
    labels = json.loads((LABELS / f"{t}.json").read_text(encoding="utf-8"))
    tp = fn = fp = 0
    for clip, gt in labels.items():
        ears = evals[clip]
        bd = BlinkDetector(FPS, fixed_base=base, **params)
        for n, e in enumerate(ears):
            bd.update(n, float(e))
        det = [(ev["start"], ev["end"]) for ev in bd.events]
        used = [False] * len(det)
        for s, e, _ in gt:
            hit = [j for j, d in enumerate(det) if not used[j] and overlaps((s, e), d)]
            if hit:
                used[hit[0]] = True
                tp += 1
            elif not (e >= len(ears) - 1 and ears[-1] / base < 0.8):
                fn += 1                  # 클립 끝에서 감긴 채 잘린 깜빡임은 제외
        fp += used.count(False)
    return tp, fn, fp


def prf(tp, fn, fp):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


# ---------- 블록 4: 실행 ----------
if __name__ == "__main__":
    talkers = [t for t in TUNE + TEST if (LABELS / f"{t}.json").exists() and (CACHE / f"{t}_eval.npz").exists()]
    if not talkers:
        raise SystemExit("라벨 또는 EAR 캐시가 없음 → plan.md 2-2절 GRID 순서대로")
    for name, params in SETTINGS.items():
        total = np.zeros(3, int)
        for t in talkers:
            r = eval_talker(t, params)
            total += r
            p, rc, f1 = prf(*r)
            print(f"{name} {t:>4} | TP {r[0]:3d} FN {r[1]:2d} FP {r[2]:2d} | P {p:.3f} R {rc:.3f} F1 {f1:.3f}")
        p, rc, f1 = prf(*total)
        print(f"{name}  ALL | TP {total[0]} FN {total[1]} FP {total[2]} | P {p:.3f} R {rc:.3f} F1 {f1:.3f}\n")
