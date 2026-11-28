# ---------- 블록 1: import ----------
import argparse
import time
from pathlib import Path
import cv2 as cv


# ---------- 블록 2: 명령행 인자 ----------
def parse_args():
    p = argparse.ArgumentParser(description="눈 깜빡임 모니터")
    p.add_argument("--source", default="0", help="0=웹캠 번호, 그 외=영상 파일 경로")
    p.add_argument("--show", action="store_true", help="화면 표시 (서버에서는 쓰지 말 것)")
    p.add_argument("--save", default="", help="결과 영상 저장 경로 (예: outputs/result.mp4)")
    return p.parse_args()


# ---------- 블록 3: 메인 루프 ----------
def main():
    args = parse_args()
    if args.source.isdigit():                       # "0" → 웹캠
        cap = cv.VideoCapture(int(args.source))
    else:                                           # 그 외 → 영상 파일
        cap = cv.VideoCapture(args.source)
    if not cap.isOpened():
        raise SystemExit(f"입력을 열 수 없음: {args.source}")

    src_fps = cap.get(cv.CAP_PROP_FPS)              # 영상에 기록된 fps (웹캠은 0일 수 있음)
    n_total = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
    print(f"입력: {args.source} | 기록 fps {src_fps:.1f} | 총 프레임 {n_total}")

    writer = None
    n, t0 = 0, time.perf_counter()
    while True:
        ret, frame = cap.read()                     # frame: (H, W, 3) uint8 BGR
        if not ret:                                 # 영상 끝 또는 읽기 실패
            break
        n += 1
        proc_fps = n / (time.perf_counter() - t0)
        cv.putText(frame, f"frame {n}  proc FPS {proc_fps:.1f}", (10, 30),
                   cv.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

        if args.save:
            if writer is None:                      # 첫 프레임에서 크기를 안 뒤에 생성
                h, w = frame.shape[:2]
                Path(args.save).parent.mkdir(parents=True, exist_ok=True)
                fourcc = cv.VideoWriter_fourcc(*"mp4v")
                writer = cv.VideoWriter(args.save, fourcc, src_fps or 30.0, (w, h))
            writer.write(frame)

        if args.show:
            cv.imshow("blink monitor (q: quit)", frame)
            if cv.waitKey(1) & 0xFF == ord("q"):
                break

    # ---------- 블록 4: 정리, 결과 출력 ----------
    elapsed = time.perf_counter() - t0
    if n > 0:
        print(f"처리 {n}프레임 / {elapsed:.2f}s | 평균 처리 FPS {n / elapsed:.1f} "
              f"| 프레임당 {elapsed / n * 1000:.2f} ms")
    cap.release()
    if writer is not None:
        writer.release()
    if args.show:
        cv.destroyAllWindows()


if __name__ == "__main__":
    main()
