# ---------- 블록 1: import, 설정 ----------
import argparse
import time
from pathlib import Path
import numpy as np
import cv2 as cv
import matplotlib.pyplot as plt
from src.face_eye import FaceEyeDetector
from src.openness import openness
from src.blink import BlinkDetector                                        # NEW
from src.stats import BlinkStats                                           # NEW

# 깜빡임 판정 설정 v4 = v2 + 닫힘 속도 필터(v3) + 연속 깜빡임 분할 (근거: docs/results.md 1-1 ~ 1-6)
BLINK_PARAMS = {"k_close": 0.75, "k_open": 0.80, "max_close_sec": 0.7, "min_speed": 1.5,
                "split_rise": 0.25}                 # v4: 연속 깜빡임 나누기 (results.md 1-6)


# ---------- 블록 2: 명령행 인자 ----------
def parse_args():
    p = argparse.ArgumentParser(description="눈 깜빡임 모니터")
    p.add_argument("--source", default="data/talking_face/talkingFace/talking.avi",
                   help="0=웹캠 번호, 그 외=영상 파일 경로")
    p.add_argument("--show", action="store_true", help="화면에 표시")
    p.add_argument("--fps", type=float, default=0,
                   help="실제 fps (0=영상 기록값 사용). talking.avi 는 25")
    p.add_argument("--delay", type=int, default=1,
                   help="프레임 사이 대기 ms (1=최대속도, 40=25fps 원래 속도, 200=느리게)")
    p.add_argument("--plot", action="store_true",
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
    bd = BlinkDetector(fps, **BLINK_PARAMS)         # NEW: dict 를 이름=값 인자로 풀어서 전달
    stats = BlinkStats(window_sec=60)               # NEW: 최근 60초 분당 횟수
    ears = []                                       # 프레임별 평균 EAR (얼굴 없으면 nan)
    paused = False                                  # 스페이스로 일시정지 토글
    flash_until = -1                                # NEW: 이 프레임 번호까지 "BLINK" 표시

    n = 0
    t0 = time.perf_counter()
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        idx = n                                     # NEW: 이번 프레임 번호 (0부터)
        ts_ms = int(n * 1000 / fps)                 # 0, 40, 80, ... ms (25fps 일 때)
        n += 1

        out = det.detect(frame, ts_ms)
        if out is None:
            avg = np.nan
            text = "no face"
        else:
            r, l, avg = openness(out)
            text = f"EAR R {r:.3f}  L {l:.3f}  avg {avg:.3f}"
            for x, y in np.vstack([out["right"], out["left"]]):
                cv.circle(frame, (int(x), int(y)), 2, (0, 255, 255), -1)
        ears.append(avg)

        # NEW: 깜빡임 판정 → 통계
        ev = bd.update(idx, avg)
        if ev is not None:
            stats.add(idx / fps, ev["ratio"], ev["incomplete"])
            flash_until = idx + int(0.3 * fps)      # 0.3초 동안 BLINK 글자 표시
        rate = stats.per_minute(idx / fps)          # 영상 시간 기준 (재생 속도와 무관)
        inc = stats.incomplete_ratio(idx / fps)     # 최근 60초 불완전 비율 (적으면 None)

        proc_fps = n / (time.perf_counter() - t0)
        cv.putText(frame, f"frame {n}  FPS {proc_fps:.1f}", (10, 30),
                   cv.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv.putText(frame, text, (10, 60),
                   cv.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        rate_text = "measuring..." if rate is None else f"{rate:.1f} / min"
        inc_text = "--" if inc is None else f"{inc * 100:.0f}%"
        cv.putText(frame, f"blinks {stats.total}  rate {rate_text}  incomplete {inc_text}  [{bd.state}]",
                   (10, 90), cv.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
        if idx <= flash_until:                                                  # NEW
            cv.putText(frame, "BLINK", (10, 130),
                       cv.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)

        if args.show:
            cv.imshow("blink monitor (q: quit, space: pause)", frame)
            key = cv.waitKey(0 if paused else args.delay) & 0xFF
            if key == ord("q"):
                break
            if key == ord(" "):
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
    minutes = n / fps / 60                                                     # NEW
    if minutes > 0:
        print(f"깜빡임 {stats.total}회 / {minutes:.2f}분 → 분당 {stats.total / minutes:.1f}회 "
              f"| 길어서 버림 {bd.n_long} | 얼굴 놓쳐 취소 {bd.n_lost} | 설정 {BLINK_PARAMS}")
        print(f"불완전 {stats.total_incomplete}회 "
              f"({stats.total_incomplete / max(stats.total, 1) * 100:.0f}%, 기준 ≥ {bd.k_incomplete})")

    if args.plot and len(e) > 0:
        t = np.arange(len(e)) / fps                 # 프레임 번호 → 초
        plt.figure(figsize=(12, 3))
        plt.plot(t, e, lw=0.8)
        for ev in bd.events:                                                   # NEW
            plt.axvspan(ev["start"] / fps, (ev["end"] + 1) / fps, color="red", alpha=0.25)
        plt.xlabel("time (s)")
        plt.ylabel("EAR (avg)")
        plt.title(f"{args.source}  blinks {stats.total}")                      # FIX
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