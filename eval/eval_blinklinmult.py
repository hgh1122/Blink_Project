"""최신 깜빡임 전용 딥러닝 모델(BlinkLinMulT, J. Imaging 2023)과 비교
- 모델: densenet121-union(프레임 단위), blinklint-union(트랜스포머 시계열), blinkcnn(v2, ConvNeXt)
- 준비: uv pip install "blinklinmult[onnx]"
        가중치 3개를 https://huggingface.co/fodorad/blink_detection 에서 받아 models/ext/ 에 둠
        (densenet121-union.onnx, blinklint-union.onnx, blinkcnn.onnx — MIT 라이선스, 저장소에는 안 넣음)
- 실행: uv run python -m eval.eval_blinklinmult        (눈 사진 추출·점수 계산은 outputs/blinklinmult/ 에 캐시)
- 공정 비교: 모든 방법에 같은 상태 머신(v4)·같은 매칭 규칙. 모델 자체 운영점(threshold) 결과도 같이 출력"""
# ---------- 블록 1: import, 설정 ----------
import json
import logging
from pathlib import Path
import numpy as np
import cv2 as cv
from src.face_eye import FaceEyeDetector
from src.blink import BlinkDetector
from eval.eval_dataset import load_tag, match_events
from eval.eval_eyeblink8 import real_fps, tag_range, in_range

logging.disable(logging.WARNING)           # 패키지의 '창 길이' 경고 숨김 (stride 로 처리함)
EXT = Path("models/ext")
CACHE = Path("outputs/blinklinmult")
MODELS = {"densenet121-union": "densenet121-union.onnx",
          "blinklint-union": "blinklint-union.onnx",
          "blinkcnn-onnx": "blinkcnn.onnx"}
OWN_POINT = {"densenet121-union": (0.5, None), "blinklint-union": (0.5, None),
             "blinkcnn-onnx": (0.53, 0.53 * 0.25)}          # 패키지에 등록된 각 모델의 운영점
V4 = {"k_close": 0.75, "k_open": 0.80, "max_close_sec": 0.7, "min_speed": 1.5, "split_rise": 0.25}
GRID_T = ["s1", "s2", "s5", "s7", "s8", "s9", "s11"]


# ---------- 블록 2: 모델이 원하는 눈 사진 (64×64 컬러, 눈 너비 × 2.0 정사각형) ----------
def crops64(video, fps):
    from blinklinmult.preprocess.geometry import box_from_landmarks   # 패키지와 같은 자르기 규칙
    cap = cv.VideoCapture(str(video))
    det = FaceEyeDetector()
    out = []
    n = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        o = det.detect(frame, int(n * 1000 / fps))
        n += 1
        rgb = cv.cvtColor(frame, cv.COLOR_BGR2RGB)
        if o is None:
            out.append(np.zeros((2, 64, 64, 3), np.uint8))
            continue
        out.append(np.stack([cv.resize(box_from_landmarks(o[s]).crop(rgb), (64, 64)) for s in ("left", "right")]))
    det.close()
    cap.release()
    return np.array(out)


def closure(model, crops):
    """(T, 2, 64, 64, 3) uint8 → (T,) 두 눈 평균 '감음 확률'"""
    ps = []
    for e in range(2):
        x = crops[:, e].transpose(0, 3, 1, 2).astype(np.float32) / 255.0     # (T, 3, 64, 64), 0~1
        if model.spec.window:                                                # 시계열 모델: 15프레임 창을 5칸씩 밀며 평균
            ps.append(model.score_long(x, stride=5))
        else:                                                                # 프레임 단위 모델: 256장씩
            ps.append(np.concatenate([model.score(x[i:i + 256]) for i in range(0, len(x), 256)]))
    return np.mean(ps, axis=0)


def cached_scores(name, video, fps, models):
    """영상 1개의 모델별 감음 확률 (한 번 계산하면 outputs/blinklinmult/ 에 저장)"""
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{name}.npz"
    have = dict(np.load(f)) if f.exists() else {}
    missing = [m for m in models if m not in have]
    if missing:
        crops = crops64(video, fps)
        for m in missing:
            have[m] = closure(models[m], crops)
        np.savez(f, **have)
    return have


# ---------- 블록 3: 이벤트 뽑기 두 가지 ----------
def by_state_machine(signal_open, fps, base):
    bd = BlinkDetector(fps, fixed_base=base, **V4)
    for n, v in enumerate(signal_open):
        bd.update(n, float(v))
    return [(e["start"], e["end"]) for e in bd.events]


def by_own_point(p_closed, model_id):
    from blinklinmult.train.events import to_intervals
    thr, low = OWN_POINT[model_id]
    return [(int(a), int(b)) for a, b in to_intervals(p_closed, np.ones(len(p_closed), bool), thr, low)]


def prf(tp, fn, fp):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


# ---------- 블록 4: 실행 ----------
if __name__ == "__main__":
    from blinklinmult import BlinkDetector as BLM
    models = {m: BLM.from_pretrained(m, weights=EXT / f) for m, f in MODELS.items() if (EXT / f).exists()}
    if not models:
        raise SystemExit("models/ext/ 에 가중치가 없음 (파일 맨 위 준비 참고)")
    rows = {}

    # (a) GRID 7명 — 모든 모델이 학습에 안 쓴 사람
    for t in GRID_T:
        ear = np.load(f"outputs/ear_cache/grid/{t}_eval.npz")
        cal = np.load(f"outputs/ear_cache/grid/{t}_calib.npz")
        base = float(np.nanmedian(np.concatenate([cal[c] for c in cal.files])))
        labels = json.loads(Path(f"labels/grid/{t}.json").read_text(encoding="utf-8"))
        for clip, gt in labels.items():
            sc = cached_scores(f"grid_{t}_{clip}", f"data/grid/raw/{t}/{t}/{clip}.mpg", 25.0, models)
            dets = {"EAR (규칙 v4)": by_state_machine(ear[clip], 25.0, base)}
            for m in models:
                dets[m] = by_state_machine(1 - sc[m], 25.0, 1.0)
                dets[m + " (자체 운영점)"] = by_own_point(sc[m], m)
            cut = gt and gt[-1][1] >= len(ear[clip]) - 1 and ear[clip][-1] / base < 0.8
            for k, det in dets.items():
                used = [False] * len(det)
                r = rows.setdefault(("GRID 7명", k), [0, 0, 0])
                for a, b, _ in gt:
                    hit = [j for j, d in enumerate(det) if not used[j] and a <= d[1] and d[0] <= b]
                    if hit:
                        used[hit[0]] = True
                        r[0] += 1
                    elif not (cut and b == gt[-1][1]):
                        r[1] += 1
                r[2] += used.count(False)

    # (b) Eyeblink8 8개 — blinkcnn(v2)은 학습에 안 씀, densenet/blinklint(1.x union)·우리 CNN 은 학습에 씀
    for v in sorted(Path("data/eyeblink8/eyeblink8").glob("*/*.avi"), key=lambda p: int(p.parent.name)):
        fps = real_fps(v.with_suffix(".txt"))
        gt = load_tag(v.with_suffix(".tag"))
        a, z = tag_range(v.with_suffix(".tag"))
        sc = cached_scores(v.stem, v, fps, models)
        dets = {"EAR (규칙 v4)": by_state_machine(np.load(f"outputs/ear_cache/{v.stem}.npy"), fps, None)}
        for m in models:
            dets[m] = by_state_machine(1 - sc[m], fps, 1.0)
            dets[m + " (자체 운영점)"] = by_own_point(sc[m], m)
        for k, det in dets.items():
            p, mi, fa = match_events(gt, in_range(det, a, z))
            r = rows.setdefault(("Eyeblink8", k), [0, 0, 0])
            r[0] += len(p); r[1] += len(mi); r[2] += len(fa)

    for (data, k), (tp, fn, fp) in rows.items():
        p, rc, f1 = prf(tp, fn, fp)
        print(f"{data:10s} {k:34s} TP {tp:3d} FN {fn:3d} FP {fp:3d} | P {p:.3f} R {rc:.3f} F1 {f1:.3f}")
