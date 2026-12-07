"""영상 → 프레임마다 두 눈 32×32 패치 + EAR 저장 (CNN 학습·평가용)
실행: uv run python -m train.make_eye_crops   (data/ 아래 Eyeblink8·Talking Face, GRID 는 grid_ear 클립 목록)
결과: outputs/eye_crops/<이름>.npz  (patches (N, 2, 32, 32) uint8, ears (N,), ok (N,))"""
# ---------- 블록 1: import ----------
import sys
from pathlib import Path
import numpy as np
import cv2 as cv
from src.face_eye import FaceEyeDetector
from src.openness import openness
from src.eye_patch import both_patches, PATCH

OUT = Path("outputs/eye_crops")


# ---------- 블록 2: 영상 1개 ----------
def crop_video(path, fps, name=None):
    out_path = OUT / f"{name or Path(path).stem}.npz"
    if out_path.exists():
        return out_path
    cap = cv.VideoCapture(str(path))
    if not cap.isOpened():
        print("열기 실패:", path)
        return None
    det = FaceEyeDetector()
    patches, ears, ok = [], [], []
    n = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        out = det.detect(frame, int(n * 1000 / fps))
        if out is None:
            patches.append(np.zeros((2, PATCH, PATCH), np.uint8))
            ears.append(np.nan)
            ok.append(False)
        else:
            patches.append((both_patches(frame, out) * 255).astype(np.uint8))   # 용량 줄이려고 uint8 로 저장
            ears.append(openness(out)[2])
            ok.append(True)
        n += 1
    det.close()
    cap.release()
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out_path, patches=np.array(patches), ears=np.array(ears, np.float32),
                        ok=np.array(ok))
    print(f"{out_path.name}: {n}프레임")
    return out_path


# ---------- 블록 4: GRID 클립 (python -m train.make_eye_crops --grid s1 s2 ...) ----------
def crop_grid(talker):
    """outputs/ear_cache/grid/<t>_eval.npz 의 클립들 → outputs/eye_crops/grid_<t>.npz (클립 이름별 배열)"""
    out_path = OUT / f"grid_{talker}.npz"
    if out_path.exists():
        return
    clips = np.load(f"outputs/ear_cache/grid/{talker}_eval.npz").files
    res = {}
    for c in clips:
        p = crop_video(f"data/grid/raw/{talker}/{talker}/{c}.mpg", 25.0, f"_tmp_{talker}_{c}")
        d = np.load(p)
        res[c] = d["patches"]
        p.unlink()                                       # 클립별 임시 파일은 지움
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out_path, **res)
    print(f"{out_path.name}: 클립 {len(res)}개")


# ---------- 블록 5: 실행 (인자로 영상 경로를 주면 그것만) ----------
if __name__ == "__main__":
    from eval.eval_eyeblink8 import real_fps
    if len(sys.argv) > 2 and sys.argv[1] == "--grid":
        for t in sys.argv[2:]:
            crop_grid(t)
    elif len(sys.argv) > 1:
        for p in sys.argv[1:]:
            p = Path(p)
            fps = 25.0 if p.suffix == ".mpg" or "talking" in p.name else real_fps(p.with_suffix(".txt"))
            crop_video(p, fps, f"{p.parent.parent.name}_{p.stem}" if p.suffix == ".mpg" else None)
    else:
        crop_video("data/talking_face/talkingFace/talking.avi", 25.0)
        for v in sorted(Path("data/eyeblink8/eyeblink8").glob("*/*.avi")):
            crop_video(v, real_fps(v.with_suffix(".txt")))
