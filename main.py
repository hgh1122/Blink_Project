# ---------- 블록 1: import, 설정 ----------
import cv2 as cv

VIDEO_PATH = "samples/blink_test01.mp4"


# ---------- 블록 2: 입력 열기 ----------
cap = cv.VideoCapture(VIDEO_PATH)
if not cap.isOpened():
    raise SystemExit(f"입력을 열수 없음 : {VIDEO_PATH}")


# ---------- 블록 3: 프레임 루프 ----------
n = 0                                     # 읽은 프레임 수
while True:
 # ret: True/False, frame: (H, W, 3) uint8 BGR
    ret, frame = cap.read()
    if not ret: # 영상 끝 → frame 은 None
        break
    n += 1

    cv.imshow("blink monitor (q: quit)", frame)
    key = cv.waitKey(1) & 0xFF   # 1ms 키 대기. 안 누르면 -1 → & 0xFF → 255
    if key == ord("q"): # ord("q") = 113
        break


# ---------- 블록 4: 정리 ----------
print(f"읽은 프레임 수: {n}")
cap.release() # 파일 닫기
cv.destroyAllWindows() # imshow 창 모두닫기