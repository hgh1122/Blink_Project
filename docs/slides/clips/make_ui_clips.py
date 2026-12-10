"""main.py 를 웹캠 모드로 그대로 돌리되, 카메라·화면을 가짜로 바꿔 실제 UI 화면을 영상으로 녹화.
가짜 카메라 = talking.avi 를 640x480 으로 줄이고 시나리오대로 이동/가림, 25fps 속도로 공급."""
import sys, time, threading
sys.path.insert(0, '/home/claude/v4/repo')
sys.argv = ['main.py', '--source', '0']
import cv2 as cv, numpy as np
import main as M

SRC = '/home/claude/v4/repo/data/talking_face/talkingFace/talking.avi'
FPS = 25.0
OUT = sys.argv_out if hasattr(sys, 'argv_out') else '/home/claude/uiclip/ui_full.avi'

def shift(f, dx, dy, s=1.0):
    h, w = f.shape[:2]
    Mx = np.float32([[s, 0, dx + (1 - s) * w / 2], [0, s, dy + (1 - s) * h / 2]])
    return cv.warpAffine(f, Mx, (w, h), borderMode=cv.BORDER_CONSTANT, borderValue=(40, 40, 40))

def scenario(t):
    """t초 → (dx, dy, scale). 얼굴이 타원 밖 → 들어옴(초록) → 보정·감지 → 화면 밖(일시정지) → 복귀"""
    P0, P1 = (230, 60, 0.75), (0, -35, 0.9)
    def lerp(a, A, B):
        a = a * a * (3 - 2 * a); return tuple(x + (y - x) * a for x, y in zip(A, B))
    if t < 3.0:  return P0
    if t < 4.6:  return lerp((t - 3.0) / 1.6, P0, P1)
    if t < 13.0: return P1
    OUTP = (-600, -35, 0.9)
    if t < 13.8: return lerp((t - 13.0) / 0.8, P1, OUTP)
    if t < 17.0: return OUTP
    if t < 17.8: return lerp((t - 17.0) / 0.8, OUTP, P1)
    return P1

class FakeCam:
    n_drop = 0
    def __init__(self):
        self.cap = cv.VideoCapture(SRC); self.t0 = None; self.k = 0
        for _ in range(450): self.cap.read()            # 영상 앞부분 건너뜀
    def read(self):
        if self.t0 is None: self.t0 = time.perf_counter()
        target = self.t0 + self.k / FPS
        d = target - time.perf_counter()
        if d > 0: time.sleep(d)
        ok, f = self.cap.read()
        if not ok: return False, None
        t = self.k / FPS; self.k += 1
        f = cv.resize(f, (640, 480))
        dx, dy, s = scenario(t)
        f = shift(f, -dx, dy, s)                        # main 이 거울 반전하므로 dx 부호 반대로
        return True, f
    def get(self, p): return 30.0 if p == cv.CAP_PROP_FPS else -1
    def isOpened(self): return True
    def release(self): pass

M.open_source = lambda src, backend='auto': FakeCam()
M.measure_fps = lambda cap, live, n=60: 25.0
W = {'w': None}; T0 = [None]
keys = {}
def imshow(name, img):
    if W['w'] is None:
        h, w = img.shape[:2]
        W['w'] = cv.VideoWriter(OUT, cv.VideoWriter_fourcc(*'MJPG'), FPS, (w, h)); T0[0] = time.perf_counter()
        W['last'] = 0
    # 실제 시간에 맞춰 프레임 기록 (처리 속도와 무관하게 25fps 영상)
    n = int((time.perf_counter() - T0[0]) * FPS)
    for _ in range(max(1, n - W['last'])): W['w'].write(img)
    W['last'] = max(n, W['last'] + 1)
started = [False]
def waitKey(ms=1):
    t = time.perf_counter() - (T0[0] or time.perf_counter())
    if not started[0] and t > 1.2: started[0] = True; return ord('s')
    if t > 23.5: return ord('q')
    time.sleep(max(ms, 1) / 1000 * 0.2)
    return 255
cv.imshow = imshow; cv.waitKey = waitKey
cv.namedWindow = lambda *a, **k: None; cv.setMouseCallback = lambda *a, **k: None
cv.getWindowProperty = lambda *a, **k: 1
M.cv.imshow = imshow; M.cv.waitKey = waitKey
cv.destroyAllWindows = lambda *a: None
M.cv.destroyAllWindows = cv.destroyAllWindows
try:
    M.main()
finally:
    if W['w'] is not None: W['w'].release()
