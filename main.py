# ---------- 블록 1: import ----------
import argparse
import time
from pathlib import Path                                                   # NEW
import numpy as np
import cv2 as cv
import matplotlib.pyplot as plt                                            # NEW
from src.face_eye import FaceEyeDetector
from src.openness import openness


# ---------- 블록 2: 명령행 인자 ----------
def parse_args():
    p = argparse.ArgumentParser(description="눈 깜빡임 모니터")
    p.add_argument("--source", default="data/talking_face/talkingFace/talking.avi",
                   help="0=웹캠 번호, 그 외=영상 파일 경로")
    p.add_argument("--show", action="store_true", help="화면에 표시")
    p.add_argument("--fps", type=float, default=0,
                   help="실제 fps (0=영상 기록값 사용). talking.avi 는 25")
    p.add_argument("--delay", type=int, default=1,                         # NEW
                   help="프레임 사이 대기 ms (1=최대속도, 40=25fps 원래 속도, 200=느리게)")
    p.add_argument("--plot", action="store_true",                          # NEW
                   help="끝나면 EAR 그래프 저장·표시")
    return p.parse_args()


# ---------- 블록 3: 입력 열기 ----------
def open_source(source):
    if source.isdigit():                            # "0" 같은 숫자 문자열 → 웹캠 번호
        cap = cv.VideoCapture(int(source))
    else:                                           # 그 외 → 영상 파일 경로
        cap = cv.VideoCapture(source)
    if not cap.isOpened():
        raise SystemExit(f"입력을 열 수 없음: {source}")
    return cap


# ---------- 블록 4: 메인 루프 ----------
def main():
    args = parse_args()
    cap = open_source(args.source)

    src_fps = cap.get(cv.CAP_PROP_FPS)
    n_total = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
    fps = args.fps or src_fps or 30.0               # 0 이 아닌 첫 값
    print(f"입력: {args.source} | 기록 fps {src_fps:.1f} | 사용 fps {fps:.1f} | 총 프레임 {n_total}")

    det = FaceEyeDetector()                         # 모델 로드는 루프 밖에서 한 번만
    ears = []                                       # 프레임별 평균 EAR (얼굴 없으면 nan)
    paused = False                                  # NEW: 스페이스로 일시정지 토글

    n = 0
    t0 = time.perf_counter()
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        ts_ms = int(n * 1000 / fps)                 # 0, 40, 80, ... ms (25fps 일 때)
        n += 1

        out = det.detect(frame, ts_ms)
        if out is None:
            ears.append(np.nan)
            text = "no face"
        else:
            r, l, avg = openness(out)
            ears.append(avg)
            text = f"EAR R {r:.3f}  L {l:.3f}  avg {avg:.3f}"
            for x, y in np.vstack([out["right"], out["left"]]):
                cv.circle(frame, (int(x), int(y)), 2, (0, 255, 255), -1)

        proc_fps = n / (time.perf_counter() - t0)
        cv.putText(frame, f"frame {n}  FPS {proc_fps:.1f}", (10, 30),
                   cv.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv.putText(frame, text, (10, 60),
                   cv.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

        if args.show:
            cv.imshow("blink monitor (q: quit, space: pause)", frame)
            key = cv.waitKey(0 if paused else args.delay) & 0xFF            # NEW
            if key == ord("q"):
                break
            if key == ord(" "):                                            # NEW
                paused = not paused                 # True ↔ False (C의 paused = !paused)

    # ---------- 블록 5: 정리, 결과 출력 ----------
    elapsed = time.perf_counter() - t0
    if n > 0:
        print(f"처리 {n}프레임 / {elapsed:.2f}s | 평균 FPS {n / elapsed:.1f} "
              f"| 프레임당 {elapsed / n * 1000:.2f} ms")
    e = np.array(ears)
    if np.any(~np.isnan(e)):
        print(f"EAR 평균 {np.nanmean(e):.3f} | 최소 {np.nanmin(e):.3f} | "
              f"최대 {np.nanmax(e):.3f} | 얼굴 못 찾은 프레임 {np.isnan(e).sum()}")

    if args.plot and len(e) > 0:                                           # NEW
        t = np.arange(len(e)) / fps                 # 프레임 번호 → 초
        plt.figure(figsize=(12, 3))
        plt.plot(t, e, lw=0.8)
        plt.xlabel("time (s)")
        plt.ylabel("EAR (avg)")
        plt.title(args.source)
        plt.grid(alpha=0.3)
        Path("outputs").mkdir(exist_ok=True)
        plt.savefig("outputs/ear_plot.png", dpi=120, bbox_inches="tight")
        plt.show()                                  # 창을 닫으면 다음 줄로

    det.close()
    cap.release()
    if args.show:
        cv.destroyAllWindows()


if __name__ == "__main__":
    main()