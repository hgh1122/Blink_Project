# ---------- 블록 1: import ----------
import argparse
import time
import cv2 as cv


# ---------- 블록 2: 명령행 인자 ----------
def parse_args():
    p = argparse.ArgumentParser(description="눈 깜빡임 모니터")
    p.add_argument("--source", default="data/talking_face/talkingFace/talking.avi",
                   help="0=웹캠 번호, 그 외=영상 파일 경로")
    p.add_argument("--show", action="store_true", help="화면에 표시")
    return p.parse_args()

# ---------- 블록 2: 입력 열기 ----------
def open_source(source):
    if source.isdigit():
        cap = cv.VideoCapture(int(source))
    else:
        cap = cv.VideoCapture(source)
    if not cap.isOpened():
        raise SystemExit(f"입력을 열 수 없음: {source}")
    return cap


# ---------- 블록 3: 프레임 루프 ----------
def open_source(source):
    if source.isdigit(): # "0" 같은 숫자 문자열 -> 웹캠 번호
        cap = cv.VideoCapture(int(source))
    else:   # 그 외 -> 영상 파일 경로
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
    print(f"입력: {args.source} | 기록 fps {src_fps:.1f} | 총 프레임 {n_total}")
    
    n = 0
    t0 = time.perf_counter()
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        n += 1
        proc_fps = n / (time.perf_counter() - t0)
        cv.putText(frame, f"frame {n}  FPS {proc_fps:.1f}", (10, 30),
                   cv.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

        if args.show:
            cv.imshow("blink monitor (q: quit)", frame)
            if cv.waitKey(1) & 0xFF == ord("q"):
                break
            
    # ---------- 블록 5: 정리, 결과 출력 ----------
    elapsed = time.perf_counter() - t0
    if n > 0:
        print(f"처리 {n}프레임 / {elapsed:.2f}s | 평균 FPS {n / elapsed:.1f} "
              f"| 프레임당 {elapsed / n * 1000:.2f} ms")
    cap.release()
    if args.show:
        cv.destroyAllWindows()
            
if __name__=="__main__":
    main()