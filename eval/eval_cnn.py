"""규칙(EAR) vs CNN 비교 — 한 번도 학습에 안 쓴 사람(Talking Face, GRID 7명)에서
먼저: train.make_eye_crops, train.train_eye_cnn, (GRID) eval.grid_ear + make_eye_crops --grid
실행: uv run python -m eval.eval_cnn"""
# ---------- 블록 1: import, 설정 ----------
import json
import time
from pathlib import Path
import numpy as np
import keras
from src.blink import BlinkDetector
from eval.eval_dataset import load_tag, match_events
from eval.eval_eyeblink8 import real_fps, tag_range, in_range
from train.train_eye_cnn import frame_labels, EB8, VAL_VIDEO

CROPS = Path("outputs/eye_crops")
GRID_T = ["s1", "s2", "s5", "s7", "s8", "s9", "s11"]
V4 = {"k_close": 0.75, "k_open": 0.80, "max_close_sec": 0.7, "min_speed": 1.5, "split_rise": 0.25}


# ---------- 블록 2: CNN 신호 ----------
def cnn_open(model, patches):
    """(N, 2, 32, 32) uint8 → (N,) 눈 뜬 정도 = 1 - 두 눈 평균 '감았을 확률'"""
    x = patches.reshape(-1, 32, 32, 1).astype(np.float32) / 255.0
    p = model.predict(x, batch_size=1024, verbose=0).reshape(-1, 2).mean(axis=1)
    return 1.0 - p


def detect(signal, fps, params, fixed_base=None):
    bd = BlinkDetector(fps, fixed_base=fixed_base, **params)
    for n, v in enumerate(signal):
        bd.update(n, float(v))
    return [(e["start"], e["end"]) for e in bd.events]


def prf(tp, fn, fp):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


# ---------- 블록 3: 프레임 단위 (Talking Face 사람 라벨) ----------
def frame_eval(model):
    d = np.load(CROPS / "talking.npz")
    lab = frame_labels("data/talking_face/talkingFace/talking.tag", len(d["ok"]))
    keep = (lab >= 0) & d["ok"]
    ear = d["ears"] / np.nanmedian(d["ears"])                     # 기준값으로 나눈 EAR
    s_cnn = cnn_open(model, d["patches"])
    # EAR 임계값은 학습용 Eyeblink8 영상에서 고름 (CNN 과 같은 조건: 테스트 사람은 안 봄)
    best_t, best = 0.5, 0
    eb = [(np.load(CROPS / f"{next(v.glob('*.avi')).stem}.npz"), v) for v in EB8.iterdir() if v.is_dir()]
    for t in np.arange(0.3, 0.8, 0.01):
        accs = []
        for dd, v in eb:
            lb = frame_labels(next(v.glob("*.tag")), len(dd["ok"]))
            k = (lb >= 0) & dd["ok"]
            r = dd["ears"][k] / np.nanmedian(dd["ears"])
            accs.append(0.5 * (np.mean(r[lb[k] == 1] < t) + np.mean(r[lb[k] == 0] >= t)))
        if np.mean(accs) > best:
            best, best_t = np.mean(accs), t
    rows = {}
    for name, pred in (("EAR", ear[keep] < best_t), ("CNN", s_cnn[keep] < 0.5)):
        y = lab[keep] == 1
        rows[name] = (np.mean(pred == y), 0.5 * (np.mean(pred[y]) + np.mean(~pred[~y])),
                      np.mean(pred[y]), np.mean(y[pred]) if pred.any() else 0)
    return best_t, rows, int((lab[keep] == 1).sum()), int((lab[keep] == 0).sum())


# ---------- 블록 4: 깜빡임 단위 ----------
def blink_eval(model):
    res = {}
    # Talking Face
    d = np.load(CROPS / "talking.npz"); gt = load_tag("data/talking_face/talkingFace/talking.tag")
    sig = {"EAR": (d["ears"], None), "CNN": (cnn_open(model, d["patches"]), 1.0)}
    for k, (s, fb) in sig.items():
        p, m, f = match_events(gt, detect(s, 25.0, V4, fb))
        res[("Talking Face", k)] = (len(p), len(m), len(f))
    # Eyeblink8 검증 영상 (학습에 안 쓴 영상 1개)
    v = next((EB8 / VAL_VIDEO).glob("*.avi")); fps = real_fps(v.with_suffix(".txt"))
    d = np.load(CROPS / f"{v.stem}.npz"); gt = load_tag(v.with_suffix(".tag")); a, z = tag_range(v.with_suffix(".tag"))
    for k, (s, fb) in {"EAR": (d["ears"], None), "CNN": (cnn_open(model, d["patches"]), 1.0)}.items():
        p, m, f = match_events(gt, in_range(detect(s, fps, V4, fb), a, z))
        res[(f"Eyeblink8 #{VAL_VIDEO}", k)] = (len(p), len(m), len(f))
    # GRID 7명 (클립 단위, labels/grid)
    for k in ("EAR", "CNN"):
        tot = np.zeros(3, int)
        for t in GRID_T:
            ear = np.load(f"outputs/ear_cache/grid/{t}_eval.npz"); cal = np.load(f"outputs/ear_cache/grid/{t}_calib.npz")
            base = float(np.nanmedian(np.concatenate([cal[c] for c in cal.files])))
            pc = np.load(CROPS / f"grid_{t}.npz")
            G = json.loads(Path(f"labels/grid/{t}.json").read_text(encoding="utf-8"))
            for clip, gt in G.items():
                s = ear[clip] if k == "EAR" else cnn_open(model, pc[clip])
                det = detect(s, 25.0, V4, base if k == "EAR" else 1.0)
                used = [False] * len(det)
                for a_, b_, _ in gt:
                    hit = [j for j, dd in enumerate(det) if not used[j] and a_ <= dd[1] and dd[0] <= b_]
                    if hit:
                        used[hit[0]] = True; tot[0] += 1
                    elif not (b_ >= 74 and ear[clip][-1] / base < 0.8):
                        tot[1] += 1
                tot[2] += used.count(False)
        res[("GRID 7명", k)] = tuple(tot)
    return res


# ---------- 블록 5: 실행 ----------
if __name__ == "__main__":
    model = keras.models.load_model("models/eye_cnn.keras")
    x = np.random.rand(2, 32, 32, 1).astype(np.float32)
    model.predict(x, verbose=0)
    t0 = time.perf_counter()
    for _ in range(200):
        model(x, training=False)                     # 실시간처럼 한 프레임(두 눈)씩
    ms = (time.perf_counter() - t0) / 200 * 1000
    thr, rows, n_c, n_o = frame_eval(model)
    print(f"[프레임 단위] Talking Face 감음 {n_c}프레임 / 뜸 {n_o}프레임 (EAR 임계값 {thr:.2f}는 Eyeblink8에서 고름)")
    for k, (acc, bacc, rec, pre) in rows.items():
        print(f"  {k}: 정확도 {acc:.3f} | 균형 정확도 {bacc:.3f} | 감음 재현율 {rec:.3f} | 감음 정밀도 {pre:.3f}")
    print(f"[속도] CNN 한 프레임(두 눈) {ms:.2f} ms")
    print("[깜빡임 단위] 같은 상태 머신(v4)에 EAR 대신 CNN 출력(1 - 감음 확률)")
    for (data, k), r in blink_eval(model).items():
        p, rc, f1 = prf(*r)
        print(f"  {data:14s} {k}: TP {r[0]:3d} FN {r[1]:3d} FP {r[2]:3d} | P {p:.3f} R {rc:.3f} F1 {f1:.3f}")
