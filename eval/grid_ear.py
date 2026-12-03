"""GRID 클립별 EAR 계산 → outputs/ear_cache/grid/ 에 저장 (라벨링·평가용)
실행: uv run python -m eval.grid_ear"""
# ---------- 블록 1: import, 경로 ----------
import argparse
from pathlib import Path
import numpy as np
import cv2 as cv
from src.face_eye import FaceEyeDetector
from src.openness import openness

RAW = Path("data/grid/raw")
CACHE = Path("outputs/ear_cache/grid")
TALKERS = ["s1", "s2", "s4", "s5", "s6", "s7", "s8", "s9", "s10"]
FPS = 25.0                                   # GRID 는 25fps 고정


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--talkers", nargs="+", default=TALKERS)   # 예: --talkers s1 s2
    p.add_argument("--recompute", action="store_true")
    return p.parse_args()


# ---------- 블록 2: 클립 나누기 ----------
def split_clips(talker):
    """1000개 → 평가용 40개(0,25,50,...번째), 보정용 5개(12,212,412,...번째)"""
    d = RAW / talker / talker                          # 압축 해제 구조가 sN/sN/
    clips = sorted(p for p in d.glob("*.mpg")
                   if not p.name.startswith("._"))     # 맥 찌꺼기 파일 제외
    return clips[::25], clips[12::200]                 # [시작:끝:간격] 슬라이싱


# ---------- 블록 3: 클립 1개 → EAR 배열 ----------
def clip_ears(path):
    cap = cv.VideoCapture(str(path))                   # Path → str
    if not cap.isOpened():
        print(f"  열기 실패: {path.name}")
        return None
    det = FaceEyeDetector()                            # 클립마다 새로 (추적·타임스탬프 초기화)
    ears = []
    n = 0
    while True:
        ok, frame = cap.read()                         # frame: (288, 360, 3) uint8
        if not ok:
            break
        out = det.detect(frame, int(n * 1000 / FPS))   # 0, 40, 80 ... ms
        ears.append(openness(out)[2] if out is not None else np.nan)
        n += 1
    det.close()
    cap.release()
    return np.array(ears, dtype=np.float32)            # (75,) float32


# ---------- 블록 4: 화자 1명 처리 ----------
def run_talker(talker, recompute):
    out_eval = CACHE / f"{talker}_eval.npz"
    out_calib = CACHE / f"{talker}_calib.npz"
    if out_eval.exists() and out_calib.exists() and not recompute:
        print(f"{talker}: 캐시 있음, 건너뜀")
        return

    ev, ca = split_clips(talker)
    if not ev:
        print(f"{talker}: 클립 없음")
        return

    CACHE.mkdir(parents=True, exist_ok=True)
    for clips, path in ((ev, out_eval), (ca, out_calib)):
        res = {}                                       # {"bbaf2n": (75,) 배열, ...}
        for p in clips:
            e = clip_ears(p)
            if e is not None:
                res[p.stem] = e                        # stem = 확장자 뺀 파일 이름
        np.savez(path, **res)                          # dict 를 이름=배열 쌍으로 저장

    # 요약: 보정 기준값, 얼굴 놓친 프레임 수
    calib = np.load(out_calib)
    evals = np.load(out_eval)
    base = float(np.nanmedian(np.concatenate([calib[k] for k in calib.files])))
    n_nan = int(sum(np.isnan(evals[k]).sum() for k in evals.files))
    print(f"{talker}: 평가 {len(evals.files)}개, 보정 {len(calib.files)}개, "
          f"얼굴 놓침 {n_nan}프레임, 기준 EAR {base:.3f}")


if __name__ == "__main__":
    args = parse_args()
    for t in args.talkers:
        run_talker(t, args.recompute)