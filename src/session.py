# 웹캠 측정 흐름 (화면 상태 머신) + 얼굴 위치 가이드 + 버튼·도움말 + 종료 분석 화면
#
#   대기(IDLE) ─[시작]→ 얼굴 맞추기(ALIGN) ─(초록 1초 유지)→ 감지(RUN: 처음 3초는 보정)
#                         ↑                                     │
#                         └────── 얼굴 1초 이상 놓침 = 일시정지 ──┘
#   감지 ─[종료]→ 분석 화면 (요약 + 그래프 저장)
#
# 영상 파일은 사람이 얼굴을 맞출 수 없으므로 처음부터 RUN 이고 일시정지도 하지 않는다.

# ---------- 블록 1: import, 상수 ----------
import csv
import time
from pathlib import Path
import numpy as np
import cv2 as cv
from src.ui import put_texts

# MediaPipe 478점 중 얼굴 윤곽(이마 → 오른쪽 → 턱 → 왼쪽) 36점 번호
FACE_OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378,
             400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21,
             54, 103, 67, 109]
NOSE_TIP = 1
WHITE, GREEN, GRAY = (255, 255, 255), (80, 220, 80), (150, 150, 150)
BAR_H = 52                                          # 맨 아래 버튼 줄 높이

HELP_LINES = [
    "도움말 (H 키로 닫기)",
    "",
    "[감지 시작] / S : 얼굴 가이드가 나옴 → 흰 타원 안에 얼굴을 맞추기",
    "   초록색이 1초 유지되면 가이드가 사라지고 3초 보정(평소 눈 크기 측정) 후 감지 시작",
    "[감지 종료] / E : 감지를 끝내고 분석 화면 (outputs/report_*.png, .csv 저장)",
    "얼굴을 1초 이상 놓치면 일시정지 → 가이드에 다시 맞추면 이어서 (멈춘 시간은 빼고 계산)",
    "",
    "M : 얼굴 그물망 켜기/끄기     Space : 화면 멈춤     B : 깜빡임 직접 표시(정답용)",
    "Q : 분석 없이 바로 끝내기",
    "",
    "아래 그래프: 평소 눈 크기(기준값) 대비 지금 눈 크기. 파랑 점 = 깜빡임, 주황 점 = 불완전 깜빡임",
    "참고용 측정 도구이며 의료 진단이 아닙니다.",
]


# ---------- 블록 2: 상태 머신 ----------
class Session:
    def __init__(self, live, hold_sec=1.0, lost_sec=1.0, recal_sec=30.0):
        self.live = live
        self.phase = "IDLE" if live else "RUN"
        self.hold_sec = hold_sec                    # 가이드가 초록인 채로 이만큼 유지되면 시작
        self.lost_sec = lost_sec                    # 감지 중 얼굴을 이만큼 놓치면 일시정지
        self.recal_sec = recal_sec                  # 이보다 오래 멈췄다 돌아오면 기준값 다시 측정
        self.ok_since = None                        # 가이드 조건을 처음 만족한 시각
        self.lost_since = None                      # 얼굴을 처음 놓친 시각
        self.paused_at = None                       # 일시정지된 시각 (None = 처음 시작 전)
        self.last = None                            # 지난 프레임 시각
        self.t_act = 0.0                            # 실제로 감지한 시간 (일시정지·대기 제외)
        self.pauses = []                            # 일시정지가 일어난 t_act (분석 그래프용)
        self.hint = ""                              # 가이드 안내 문구
        self.ok = False                             # 이번 프레임 가이드 조건 만족?
        self.help = False
        self.ended = False                          # True 가 되면 main 이 루프를 끝냄
        self.buttons = {}                           # 이름 → (x0, y0, x1, y1), 화면 좌표
        self.clicked = None                         # 마우스로 누른 버튼 (main 이 꺼내 씀)

    # 마우스 콜백: OpenCV 가 클릭할 때마다 불러 줌 (C 의 함수 포인터 콜백과 같음)
    def on_mouse(self, event, x, y, flags, param):
        if event == cv.EVENT_LBUTTONDOWN:
            for name, (x0, y0, x1, y1) in self.buttons.items():
                if x0 <= x <= x1 and y0 <= y <= y1:
                    self.clicked = name

    def command(self, name):
        """버튼·키 공통 처리: 'start', 'stop', 'help'"""
        if name == "start" and self.phase == "IDLE":
            self.phase, self.ok_since = "ALIGN", None
        elif name == "stop" and self.phase != "IDLE":
            self.ended = True
        elif name == "help":
            self.help = not self.help

    def check_face(self, out, w, h):
        """얼굴이 가이드 타원에 맞는지 → (맞음 여부, 안내 문구)"""
        if out is None:
            return False, "얼굴이 안 보여요. 카메라 정면에 앉아 주세요"
        ex, ey, ax, ay = guide_ellipse(w, h)
        pts = out["all"]                            # (478, 2) 픽셀 좌표
        x0, y0 = pts.min(axis=0)
        x1, y1 = pts.max(axis=0)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2       # 얼굴 중심
        size = (y1 - y0) / (2 * ay)                 # 얼굴 높이 ÷ 타원 높이 (1 이면 꽉 참)
        rc, lc = out["right"].mean(axis=0), out["left"].mean(axis=0)   # 두 눈 중심
        dxe = abs(lc[0] - rc[0]) + 1e-6             # 두 눈 사이 거리 (0 으로 나누기 방지)
        roll = abs(lc[1] - rc[1]) / dxe             # 눈 높이 차 → 고개 기울임
        yaw = abs(pts[NOSE_TIP][0] - (rc[0] + lc[0]) / 2) / dxe   # 코가 두 눈 가운데서 벗어난 정도
        # 화면은 거울처럼 좌우를 뒤집어 보여 주므로 화면 방향 = 사용자가 움직일 방향
        if size < 0.65:
            return False, "조금 더 가까이 와 주세요"
        if size > 1.05:
            return False, "조금 더 멀리 가 주세요"
        if (cx - ex) / ax < -0.25:
            return False, "오른쪽으로 조금 옮겨 주세요"
        if (cx - ex) / ax > 0.25:
            return False, "왼쪽으로 조금 옮겨 주세요"
        cy -= ay * 0.08                             # 점들은 이마 중간까지만 있어서 중심이 타원 중심보다 조금 아래가 정상
        if (cy - ey) / ay < -0.3:
            return False, "조금 아래로 내려와 주세요"
        if (cy - ey) / ay > 0.3:
            return False, "조금 위로 올라와 주세요"
        if roll > 0.12 or yaw > 0.18:
            return False, "고개를 바로 하고 화면 정면을 봐 주세요"
        return True, "좋아요, 그대로 유지하세요"

    def update(self, out, now, w, h):
        """매 프레임 1번. now = 현재 시각(초) → dict
        feed : 이번 프레임을 깜빡임 판정에 넣을지
        recal: 깜빡임 판정기를 새로 만들어 기준값을 다시 잴지"""
        dt = 0.0 if self.last is None else now - self.last
        self.last = now
        res = {"feed": False, "recal": False}
        if self.phase == "IDLE":
            return res
        if self.phase == "ALIGN":
            self.ok, self.hint = self.check_face(out, w, h)
            if not self.ok:
                self.ok_since = None
            elif self.ok_since is None:
                self.ok_since = now
            elif now - self.ok_since >= self.hold_sec:          # 1초 유지 → 감지 시작
                self.phase = "RUN"
                res["recal"] = self.paused_at is None or now - self.paused_at > self.recal_sec
            return res
        # RUN
        if self.live and out is None:
            if self.lost_since is None:
                self.lost_since = now
            elif now - self.lost_since >= self.lost_sec:        # 1초 넘게 놓침 → 일시정지
                self.phase, self.paused_at = "ALIGN", now
                self.ok_since = self.lost_since = None
                self.pauses.append(self.t_act)
                return res
        else:
            self.lost_since = None
        self.t_act += dt                            # 짧게 놓친 것(깜빡임·순간 고개 돌림)은 감지 시간에 포함
        res["feed"] = True
        return res


# ---------- 블록 3: 그리기 ----------
def guide_ellipse(w, h):
    """가이드 타원: 중심 (ex, ey), 반지름 (ax, ay). 세로가 긴 얼굴 모양"""
    return w * 0.5, h * 0.5, h * 0.24, h * 0.33


def draw_guide(frame, out, ok):
    """얼굴 맞추기 화면: 타원 밖은 어둡게, 타원 안에 얼굴 예시(눈·코·입), 내 얼굴 윤곽"""
    h, w = frame.shape[:2]
    ex, ey, ax, ay = guide_ellipse(w, h)
    c = (int(ex), int(ey))
    mask = np.zeros((h, w), np.uint8)
    cv.ellipse(mask, c, (int(ax), int(ay)), 0, 0, 360, 255, -1)          # 타원 안 = 255
    dark = (frame * 0.4).astype(np.uint8)                                # 0.4배 = 어둡게 (uint8 로 되돌림)
    frame[mask == 0] = dark[mask == 0]                                   # 타원 밖만 어둡게
    color = GREEN if ok else WHITE
    cv.ellipse(frame, c, (int(ax), int(ay)), 0, 0, 360, color, 3, cv.LINE_AA)
    # 얼굴 예시: 이 자리에 눈·코·입이 오도록 (얇은 선)
    eye_y, eye_dx = int(ey - ay * 0.12), int(ax * 0.42)
    for sx in (-1, 1):
        cv.ellipse(frame, (int(ex + sx * eye_dx), eye_y), (int(ax * 0.22), int(ay * 0.06)),
                   0, 0, 360, color, 1, cv.LINE_AA)
    cv.line(frame, (int(ex), eye_y + int(ay * 0.1)), (int(ex), int(ey + ay * 0.22)), color, 1, cv.LINE_AA)
    cv.ellipse(frame, (int(ex), int(ey + ay * 0.42)), (int(ax * 0.3), int(ay * 0.08)),
               0, 0, 180, color, 1, cv.LINE_AA)
    if out is not None:                                                  # 내 얼굴 윤곽 (같은 색)
        oval = out["all"][FACE_OVAL].astype(np.int32)
        cv.polylines(frame, [oval], True, color, 2, cv.LINE_AA)


def overlay_items(s, frame_shape, calib):
    """프레임 위 안내 글자. calib: 보정 진행률 0~1 (보정 중이 아니면 None)"""
    h, w = frame_shape[:2]
    items = []
    if s.phase == "IDLE":
        items.append(("[감지 시작] 버튼 또는 S 키를 누르면 시작합니다", (20, h // 2 - 14), 24, WHITE))
        items.append(("H : 도움말", (20, h // 2 + 22), 18, GRAY))
    elif s.phase == "ALIGN":
        head = "얼굴을 놓쳐 일시정지 — " if s.paused_at is not None else ""
        items.append((head + "흰 타원 안에 얼굴을 맞춰 주세요", (20, 52), 20, WHITE))
        items.append((s.hint, (20, h - 40), 22, GREEN if s.ok else (120, 220, 255)))
    elif calib is not None:
        items.append((f"보정 중 {calib * 100:.0f}% — 평소처럼 화면을 봐 주세요", (20, 52), 20,
                      (120, 220, 255)))
    return items


def draw_calib_bar(frame, calib):
    h, w = frame.shape[:2]
    cv.rectangle(frame, (20, 80), (w - 20, 92), GRAY, 1)
    cv.rectangle(frame, (20, 80), (20 + int((w - 40) * calib), 92), (120, 220, 255), -1)


def add_bar(s, view, live):
    """맨 아래 버튼 줄을 붙이고 버튼 위치를 기억 (마우스 클릭 판정용)"""
    h, w = view.shape[:2]
    bar = np.full((BAR_H, w, 3), 45, np.uint8)
    out = np.vstack([view, bar])
    s.buttons = {}
    items = []
    x = 10
    names = []
    if live:
        names.append(("start", "감지 시작 (S)") if s.phase == "IDLE" else ("stop", "감지 종료 (E)"))
    else:
        names.append(("stop", "분석 보기 (E)"))
    names.append(("help", "도움말 (H)"))
    for name, label in names:
        bw = 150 if name != "help" else 110
        x0, y0, x1, y1 = x, h + 8, x + bw, h + BAR_H - 8
        col = (60, 140, 60) if name == "start" else ((60, 60, 170) if name == "stop" else (90, 90, 90))
        cv.rectangle(out, (x0, y0), (x1, y1), col, -1)
        cv.rectangle(out, (x0, y0), (x1, y1), (200, 200, 200), 1)
        items.append((label, (x0 + 14, y0 + 8), 18, WHITE))
        s.buttons[name] = (x0, y0, x1, y1)
        x = x1 + 10
    status = {"IDLE": "대기", "ALIGN": "얼굴 맞추는 중", "RUN": "감지 중"}[s.phase]
    m, sec = divmod(int(s.t_act), 60)
    items.append((f"{status} · 감지 시간 {m:02d}:{sec:02d} · 일시정지 {len(s.pauses)}회",
                  (x + 10, h + 16), 18, (220, 220, 220)))
    return put_texts(out, items)


def draw_help(view):
    h, w = view.shape[:2]
    x0, y0, x1, y1 = 20, 20, w - 20, min(h - 20, 40 + 30 * len(HELP_LINES))
    roi = view[y0:y1, x0:x1]
    roi[:] = (roi * 0.25).astype(np.uint8)          # 반투명 검정 상자 (슬라이스는 원본과 메모리 공유)
    items = [(t, (x0 + 16, y0 + 14 + 28 * i), 20 if i == 0 else 16, WHITE)
             for i, t in enumerate(HELP_LINES)]
    return put_texts(view, items)


# ---------- 블록 4: 종료 분석 화면 ----------
def save_report(source, t_list, r_list, events, pauses, t_act, out_dir="outputs"):
    """t_list·r_list: 감지한 프레임의 감지 시간(초)·EAR/기준값, events: [(t, ratio, 불완전)]
    → 분석 이미지(BGR) 를 돌려주고 png·csv 로 저장"""
    import matplotlib
    import matplotlib.pyplot as plt
    stamp = time.strftime("%Y%m%d_%H%M%S")
    Path(out_dir).mkdir(exist_ok=True)
    png, csv_path = Path(out_dir) / f"report_{stamp}.png", Path(out_dir) / f"report_{stamp}.csv"

    n = len(events)
    n_inc = sum(1 for e in events if e[2])
    minutes = t_act / 60
    rate = n / minutes if minutes > 0 else 0.0

    # (a) 그래프 2개: 위 = 시간에 따른 눈 크기와 깜빡임, 아래 = 1분마다 깜빡임 수
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 5.2), gridspec_kw={"height_ratios": [3, 2]})
    a1.plot(t_list, r_list, lw=0.7, color="tab:blue")
    for t, ratio, inc in events:
        a1.plot(t, ratio, "o", ms=4, color="tab:orange" if inc else "tab:red")
    for t in pauses:
        a1.axvline(t, color="gray", ls="--", lw=0.8)
    a1.set_ylim(0, 1.3)
    a1.set_xlim(0, max(t_act, 1.0))
    a1.set_ylabel("EAR / base")
    a1.set_title("eye openness (red = blink, orange = incomplete, dashed = pause)", fontsize=9)
    a1.grid(alpha=0.3)
    nb = max(1, int(np.ceil(minutes)))
    full = np.zeros(nb)
    part = np.zeros(nb)
    for t, _, inc in events:
        k = min(int(t // 60), nb - 1)
        (part if inc else full)[k] += 1
    xs = np.arange(nb) + 1
    a2.bar(xs, full, color="tab:red", label="complete")
    a2.bar(xs, part, bottom=full, color="tab:orange", label="incomplete")
    a2.set_xticks(xs)                               # 1분, 2분, ... 정수 눈금
    a2.set_ylim(0, max(1, (full + part).max() + 1))
    a2.set_xlabel("minute")
    a2.set_ylabel("blinks")
    a2.legend(fontsize=8)
    a2.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    fig.canvas.draw()
    img = cv.cvtColor(np.asarray(fig.canvas.buffer_rgba()), cv.COLOR_RGBA2BGR)   # 그림 → 배열
    plt.close(fig)

    # (b) 위에 한글 요약 붙이기
    head = np.full((110, img.shape[1], 3), 255, np.uint8)
    img = np.vstack([head, img])
    m, sec = divmod(int(t_act), 60)
    name = f"웹캠 {source}번" if str(source).isdigit() else Path(str(source)).name
    put_texts(img, [
        (f"측정 결과  ({name}, {time.strftime('%Y-%m-%d %H:%M')})", (20, 10), 24, (40, 40, 40)),
        (f"감지 시간 {m:02d}:{sec:02d} (일시정지 {len(pauses)}회 제외)  |  깜빡임 {n}회 · 분당 {rate:.1f}회  |  "
         f"불완전 {n_inc}회 ({n_inc / max(n, 1) * 100:.0f}%)", (20, 46), 18, (40, 40, 40)),
        ("참고용 측정 결과이며 의료 진단이 아닙니다", (20, 78), 14, (120, 120, 120))])
    cv.imwrite(str(png), img)

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["sec", "ratio", "incomplete"])
        for t, ratio, inc in events:
            wr.writerow([round(t, 3), round(ratio, 3), int(inc)])
    print(f"분석 저장: {png} , {csv_path}")
    return img
