# 웹캠을 별도 스레드에서 계속 읽어 두는 클래스
#
# 왜: cap.read() 는 카메라가 다음 프레임을 줄 때까지 기다린다 (30fps 면 최대 33ms).
#     한 줄로 "읽기 → 얼굴 찾기 → 그리기" 를 하면 이 기다림과 처리 시간이 더해져서 느려진다.
#     읽기를 다른 스레드에 맡기면 처리하는 동안 다음 프레임이 미리 들어와 있으므로
#     속도 = 둘 중 느린 쪽 (더하기가 아니라 max) 이 된다.
#     처리가 카메라보다 느리면 밀린 프레임은 버리고 항상 최신 프레임을 쓴다 (실시간이 우선).
#
# C 와 비교: pthread_create 로 읽기 스레드를 만들고, mutex 로 보호하는 "최신 프레임" 변수 하나를 두는 구조.

import threading
import cv2 as cv


class CamReader:
    def __init__(self, cap):
        self.cap = cap
        self.frame = None
        self.ok = True
        self.new = threading.Event()               # 새 프레임이 들어오면 set
        self.lock = threading.Lock()               # frame 을 동시에 쓰고 읽지 않게 (C 의 mutex)
        self.running = True
        self.n_drop = 0                            # 처리가 못 따라가서 버린 프레임 수
        self.th = threading.Thread(target=self._loop, daemon=True)   # daemon = 프로그램 끝나면 같이 끝남
        self.th.start()

    def _loop(self):
        while self.running:
            ok, f = self.cap.read()                # 여기서 카메라를 기다림 (메인 스레드는 그동안 처리)
            with self.lock:
                if self.new.is_set():              # 지난 프레임을 아직 안 가져감 → 버려짐
                    self.n_drop += 1
                self.ok, self.frame = ok, f
            self.new.set()
            if not ok:
                break

    def read(self):
        """cap.read() 와 같은 모양 (ok, frame). 새 프레임이 올 때까지만 기다림"""
        if not self.new.wait(timeout=2.0):         # 2초 동안 안 오면 카메라 끊김으로 봄
            return False, None
        with self.lock:
            self.new.clear()
            return self.ok, self.frame

    # main.py 가 쓰는 나머지 VideoCapture 함수는 원래 객체로 넘김
    def get(self, prop):
        return self.cap.get(prop)

    def set(self, prop, value):
        return self.cap.set(prop, value)

    def isOpened(self):
        return self.cap.isOpened()

    def release(self):
        self.running = False
        self.th.join(timeout=1.0)
        self.cap.release()


def setup_webcam(cap, width=640, height=480, fps=30):
    """웹캠 해상도·fps 요청. MJPG 로 받으면 USB 전송량이 줄어 30fps 가 잘 나옴.
    카메라가 지원하지 않으면 무시되므로 실제 값을 다시 읽어서 돌려줌"""
    cap.set(cv.CAP_PROP_FOURCC, cv.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv.CAP_PROP_FRAME_WIDTH, width)        # 크면 얼굴 찾기 전 변환·그리기가 느려짐
    cap.set(cv.CAP_PROP_FRAME_HEIGHT, height)
    cap.set(cv.CAP_PROP_FPS, fps)
    cap.set(cv.CAP_PROP_BUFFERSIZE, 1)             # 드라이버 버퍼를 작게 → 오래된 프레임이 쌓이지 않음
    return (int(cap.get(cv.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv.CAP_PROP_FRAME_HEIGHT)),
            cap.get(cv.CAP_PROP_FPS))
