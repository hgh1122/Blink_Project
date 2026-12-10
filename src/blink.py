# ---------- 블록 1: import ----------
from collections import deque
import numpy as np


# ---------- 블록 2: 깜빡임 검출기 (상태 머신) ----------
class BlinkDetector:
    """프레임마다 EAR 을 받아 깜빡임 이벤트를 만든다.

    상태: OPEN(뜬 눈) → CLOSED(닫힘 중) → OPEN 이면 깜빡임 1회
          CLOSED 가 너무 길거나 얼굴을 놓치면 WAIT(다시 뜰 때까지 대기)
    """

    def __init__(self, fps, base_sec=10.0, warmup_sec=3.0,
                 k_close=0.75, k_open=0.85, max_close_sec=0.5,
                 min_speed=None, fixed_base=None,
                 k_incomplete=0.35, split_rise=None):    # ★ v4: 연속 깜빡임 분할 (None = 끔)
        self.fps = fps                                     # ★ 속도 계산에 필요 (프레임 → 초)
        self.k_close = k_close                      # 닫힘 진입: EAR < 기준값 × 0.75
        self.k_open = k_open                        # 열림 복귀: EAR > 기준값 × 0.85
        self.buf = deque(maxlen=int(base_sec * fps))     # 최근 10초 EAR (원형 버퍼)
        self.warmup = int(warmup_sec * fps)              # 처음 3초는 판정 보류
        self.max_close_sec = max_close_sec               # ★ fps 를 나중에 바꿀 때 다시 계산하려고 저장
        self.max_close = int(max_close_sec * fps)        # 0.5초 = 25fps 에서 12프레임
        self.min_speed = min_speed                  # ★ None 이면 속도 필터 끔 (v1/v2)
        self.fixed_base = fixed_base                # ★ None 이면 중앙값 기준값 (기존 방식)
        self.hist = deque(maxlen=4)                 # ★ 최근 4프레임 EAR (닫히기 직전 값 찾기용)
        self.k_incomplete = k_incomplete            # ★ 최소 EAR ≥ 기준값 × 0.35 이면 불완전
        self.split_rise = split_rise                # ★ v4: 반등·재하락 폭이 기준값 × 이 값 이상이면 나눔

        self.state = "OPEN"
        self.base = None                            # 기준값 (평소 EAR), 아직 없으면 None
        self.start = 0                              # 닫힘이 시작된 프레임 번호
        self.min_ear = 0.0                          # 닫힘 중 가장 작은 EAR
        self.min_n = 0                              # ★ 최소 EAR 이 나온 프레임 번호
        self.pre_ear = 0.0                          # ★ 닫히기 직전 EAR (최근 4프레임 최댓값)
        self.peak = 0.0                             # ★ v4: 최솟값 이후 가장 크게 다시 뜬 EAR
        self.peak_n = 0                             # ★ v4: 그 프레임 번호
        self.events = []                            # 확정된 깜빡임 목록
        self.n_long = 0                             # 너무 길어서 버린 횟수
        self.n_lost = 0                             # 닫힘 중 얼굴을 놓쳐 취소한 횟수
        self.n_slow = 0                             # ★ 너무 느려서 버린 횟수
        self.n_incomplete = 0                       # ★ 불완전 깜빡임 수
        self.n_split = 0                            # ★ v4: 연속 깜빡임으로 나눈 횟수

    def update(self, n, ear):
        """n: 프레임 번호(0부터), ear: float 또는 nan
        → 이번 프레임에 깜빡임이 끝났으면 이벤트 dict, 아니면 None"""
        # (a) 얼굴 없음: nan 은 비교시 항상 false, 맨처음 처리
        if np.isnan(ear):
            if self.state == "CLOSED":
                self.state = "WAIT"
                self.n_lost += 1
            return None

        # (b) 기준값: 고정값이 있으면 그대로, 없으면 최근 10초 중앙값
        self.hist.append(ear)                       # ★ 상태와 상관없이 항상 기록
        if self.state != "CLOSED":
            self.buf.append(ear)                    # 닫힘 중 값은 넣지 않음
        if self.fixed_base is not None:             # ★ is not None: 0.0 도 '값 있음'으로 처리
            self.base = self.fixed_base
        else:
            if len(self.buf) < self.warmup:
                return None                         # 명확한 기준값 없음
            self.base = float(np.median(self.buf))  # Blink시 영향을 받지 않는 중앙값
        close_th = self.base * self.k_close
        open_th = self.base * self.k_open

        # (c) 상태 전이
        if self.state == "OPEN":
            if ear < close_th:
                self.state = "CLOSED"
                self.start = n
                self.min_ear = ear
                self.min_n = n                      # ★
                self.pre_ear = max(self.hist)       # ★ 닫히기 직전 가장 크게 뜬 값
                self.peak = ear                     # ★ v4
                self.peak_n = n
        elif self.state == "CLOSED":
            if ear < self.min_ear:                  # ★ min() 대신 if: 프레임 번호도 같이 저장
                self.min_ear = ear
                self.min_n = n
                self.peak = ear                     # ★ v4: 새 최솟값이면 반등 기록도 처음부터
                self.peak_n = n
            elif ear > self.peak:
                self.peak = ear                     # ★ v4: 최솟값 이후 가장 많이 다시 뜬 값
                self.peak_n = n
            if ear > open_th:                       # 다시 눈이 떠졌을 때 Blink 판정
                self.state = "OPEN"
                return self._finish(n - 1)
            # ★ v4 연속 깜빡임: 다 뜨지 않았어도 '충분히 반등했다가 다시 충분히 내려가면'
            #    반등 꼭대기(peak)에서 앞 깜빡임을 끝내고, 거기서 새 깜빡임을 시작
            if (self.split_rise is not None
                    and (self.peak - self.min_ear) / self.base >= self.split_rise
                    and (self.peak - ear) / self.base >= self.split_rise):
                event = self._finish(self.peak_n - 1)
                self.n_split += 1
                self.start = self.peak_n            # 새 깜빡임: 상태는 CLOSED 그대로
                self.pre_ear = self.peak
                self.min_ear, self.min_n = ear, n
                self.peak, self.peak_n = ear, n
                return event
            if n - self.start + 1 > self.max_close: # 0.5초 넘게 닫힘 -> Blink x
                self.state = "WAIT"
                self.n_long += 1
        elif self.state == "WAIT":
            if ear > open_th:
                self.state = "OPEN"
        return None

    def set_fps(self, fps):
        """★ 웹캠: 감지 중 실제 처리 속도가 처음 잰 값과 달라지면 프레임↔초 환산만 새로 맞춤
        (닫힘 최대 길이, 닫힘 속도). 기준값 버퍼 길이는 그대로 둠"""
        self.fps = fps
        self.max_close = int(self.max_close_sec * fps)

    def _finish(self, end):
        """깜빡임 1회 확정 (start ~ end 프레임). 너무 느리면 버리고 None"""
        # ★ 닫힘 속도 = 감긴 깊이(기준값 대비) / 걸린 시간(초)
        dt = max((self.min_n - (self.start - 3)) / self.fps, 1 / self.fps)
        speed = (self.pre_ear - self.min_ear) / self.base / dt
        if self.min_speed is not None and speed < self.min_speed:
            self.n_slow += 1                        # ★ 천천히 내려간 것 → 깜빡임 아님
            return None
        ratio = self.min_ear / self.base            # 작을수록 깊게 감음 (0 ≈ 완전히 감음)
        incomplete = ratio >= self.k_incomplete     # ★ 덜 감았으면 True
        event = {"start": self.start, "end": end,
                 "min_ear": self.min_ear, "base": self.base,
                 "ratio": ratio, "speed": speed,
                 "incomplete": incomplete}
        self.events.append(event)
        if incomplete:
            self.n_incomplete += 1
        return event


# ---------- 블록 3: 단독 테스트 (프로젝트 폴더에서 python -m src.blink) ----------
if __name__ == "__main__":
    from pathlib import Path
    import cv2 as cv
    import matplotlib.pyplot as plt
    from src.face_eye import FaceEyeDetector    # 테스트에서만 필요한 import 는 여기서
    from src.openness import openness

    VIDEO = "data/talking_face/talkingFace/talking.avi"
    FPS = 25.0                                  # talking.avi 실제 fps (헤더의 30은 틀림)
    TRUE_BLINKS = 61                            # .tag 라벨의 정답 깜빡임 수

    cap = cv.VideoCapture(VIDEO)
    if not cap.isOpened():
        raise SystemExit(f"영상을 열 수 없음: {VIDEO}")
    det = FaceEyeDetector()
    bd = BlinkDetector(FPS)

    ears, bases = [], []                        # 그래프용: 프레임별 EAR, 기준값
    n = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        out = det.detect(frame, int(n * 1000 / FPS))
        e = openness(out)[2] if out is not None else np.nan   # [2] = 두 눈 평균
        ev = bd.update(n, e)
        if ev is not None and len(bd.events) <= 5:            # 처음 5개만 출력
            print(f"깜빡임 {len(bd.events)}: 프레임 {ev['start']}~{ev['end']} "
                  f"({(ev['end'] - ev['start'] + 1) / FPS * 1000:.0f} ms) "
                  f"최소 EAR {ev['min_ear']:.3f} / 기준 {ev['base']:.3f} = {ev['ratio']:.2f}")
        ears.append(e)
        bases.append(bd.base if bd.base is not None else np.nan)
        n += 1
    det.close()
    cap.release()

    ratios = np.array([ev["ratio"] for ev in bd.events])
    print(f"\n검출 {len(bd.events)}회 / 정답 {TRUE_BLINKS}회 | 길어서 버림 {bd.n_long} | "
          f"얼굴 놓쳐 취소 {bd.n_lost}")
    if len(ratios) > 0:
        print(f"최소EAR/기준값 비율: 평균 {ratios.mean():.2f} | 최소 {ratios.min():.2f} | "
              f"최대 {ratios.max():.2f} | 불완전(≥ {bd.k_incomplete}) {bd.n_incomplete}회 "
              f"= {bd.n_incomplete / len(bd.events) * 100:.0f}%")

    # 그래프: EAR, 두 임계값, 검출된 깜빡임 구간(빨간 띠)
    t = np.arange(n) / FPS
    b = np.array(bases)
    plt.figure(figsize=(12, 3))
    plt.plot(t, ears, lw=0.8, label="EAR")
    plt.plot(t, b * bd.k_close, "r--", lw=0.8, label=f"close ({bd.k_close})")
    plt.plot(t, b * bd.k_open, "g--", lw=0.8, label=f"open ({bd.k_open})")
    for ev in bd.events:
        plt.axvspan(ev["start"] / FPS, (ev["end"] + 1) / FPS, color="red", alpha=0.2)
    plt.xlabel("time (s)")
    plt.ylabel("EAR")
    plt.title(f"detected {len(bd.events)} blinks (ground truth {TRUE_BLINKS})")
    plt.legend(loc="lower right")
    Path("outputs").mkdir(exist_ok=True)
    plt.savefig("outputs/blink_test.png", dpi=120, bbox_inches="tight")
    plt.show()