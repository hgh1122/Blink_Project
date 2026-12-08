# ---------- 블록 1: import, 한글 글꼴 ----------
from collections import deque
from pathlib import Path
import numpy as np
import cv2 as cv
from PIL import Image, ImageDraw, ImageFont   # cv.putText 는 한글을 못 그림 → PIL 로 그림

FONT_CANDIDATES = ["C:/Windows/Fonts/malgun.ttf",                       # Windows 맑은 고딕
                   "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                   "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"]
_fonts = {}


def _font(size):
    """크기별 글꼴을 한 번만 열어 재사용 (매 프레임 파일을 열면 느림)"""
    if size not in _fonts:
        _fonts[size] = None
        for f in FONT_CANDIDATES:
            if Path(f).exists():
                _fonts[size] = ImageFont.truetype(f, size)
                break
    return _fonts[size]


def put_texts(img, items):
    """items: [(문자열, (x, y), 글자크기, (B, G, R)), ...] 를 한 번에 그림.
    PIL 변환이 느려서 프레임마다 한 번만 변환한다. 글꼴이 없으면 cv.putText(영문만)로 대신."""
    if _font(16) is None:
        for text, (x, y), size, color in items:
            cv.putText(img, text.encode("ascii", "ignore").decode(), (x, y + size),
                       cv.FONT_HERSHEY_SIMPLEX, size / 32, color, 1, cv.LINE_AA)
        return img
    if not items:
        return img
    # 속도: 전체 이미지 대신 글자가 있는 사각형 영역만 PIL 로 변환 (변환이 그리기보다 훨씬 느림)
    H, W = img.shape[:2]
    boxes = []
    for text, (x, y), size, _ in items:
        x0, y0, x1, y1 = _font(size).getbbox(text)                       # 글자 크기 (x, y 기준 상대 좌표)
        boxes.append((x + x0, y + y0, x + x1, y + y1))
    bx0 = max(0, int(min(b[0] for b in boxes)) - 2)
    by0 = max(0, int(min(b[1] for b in boxes)) - 2)
    bx1 = min(W, int(max(b[2] for b in boxes)) + 2)
    by1 = min(H, int(max(b[3] for b in boxes)) + 2)
    if bx1 <= bx0 or by1 <= by0:
        return img
    roi = img[by0:by1, bx0:bx1]                                         # 슬라이스 = 원본과 메모리 공유
    pil = Image.fromarray(cv.cvtColor(roi, cv.COLOR_BGR2RGB))          # BGR → RGB
    draw = ImageDraw.Draw(pil)
    for text, (x, y), size, (b, g, r) in items:
        draw.text((x - bx0, y - by0), text, font=_font(size), fill=(r, g, b))   # 영역 기준 좌표, PIL 은 RGB
    roi[:] = cv.cvtColor(np.array(pil), cv.COLOR_RGB2BGR)               # 원본의 그 영역에 덮어씀
    return img


# ---------- 블록 2: 얼굴 그물망 ----------
def draw_face(frame, out, mesh=False):
    """눈 6점씩은 항상, mesh=True 면 478점 전체(얼굴 그물망)도 점으로"""
    if out is None:
        return
    if mesh and "all" in out:
        for x, y in out["all"]:
            cv.circle(frame, (int(x), int(y)), 1, (200, 200, 200), -1)
    for x, y in np.vstack([out["right"], out["left"]]):
        cv.circle(frame, (int(x), int(y)), 2, (0, 255, 255), -1)


# ---------- 블록 3: 아래쪽 패널 (EAR 그래프 + 수치) ----------
class Dashboard:
    def __init__(self, fps, hist_sec=10.0, panel_h=180):
        self.n_hist = int(hist_sec * fps)
        self.ears = deque(maxlen=self.n_hist)      # 최근 10초 EAR / 기준값 (기준값 없으면 nan)
        self.marks = deque(maxlen=self.n_hist)     # 같은 길이: 0 없음, 1 완전 깜빡임 끝, 2 불완전 끝
        self.panel_h = panel_h

    def push(self, ear, base, event=None):
        """매 프레임 1번: 기준값으로 나눈 EAR 과 이번 프레임에 끝난 깜빡임 종류"""
        r = ear / base if (base and not np.isnan(ear)) else np.nan
        self.ears.append(r)
        self.marks.append(0 if event is None else (2 if event["incomplete"] else 1))

    def render(self, frame, info):
        """frame 아래에 패널을 붙인 새 이미지. info: 화면에 쓸 값들(dict)"""
        h, w = frame.shape[:2]
        panel = np.full((self.panel_h, w, 3), 30, np.uint8)            # 어두운 회색 바탕
        gw, gh, gx, gy = int(w * 0.6), self.panel_h - 40, 10, 30       # 그래프 영역

        def ypix(v):                                                   # EAR/기준값 0~1.2 → 픽셀 y
            return int(gy + gh - min(max(v, 0), 1.2) / 1.2 * gh)

        cv.rectangle(panel, (gx, gy), (gx + gw, gy + gh), (80, 80, 80), 1)
        for v, color in ((info["k_close"], (60, 60, 230)), (info["k_open"], (60, 200, 60)),
                         (info["k_incomplete"], (40, 170, 240))):      # 닫힘·열림·불완전 기준선
            cv.line(panel, (gx, ypix(v)), (gx + gw, ypix(v)), color, 1)
        arr = np.array(self.ears, dtype=np.float32)
        if len(arr) > 1:
            xs = np.arange(len(arr)) * gw / (self.n_hist - 1)
            xs += (gx + gw) - xs[-1]                                   # 오른쪽 끝 = 지금 (데이터가 적어도 오른쪽 정렬)
            pts = [(int(x), ypix(v)) for x, v in zip(xs, arr) if not np.isnan(v)]
            if len(pts) > 1:
                cv.polylines(panel, [np.array(pts, np.int32)], False, (255, 200, 80), 2)
            for x, mk in zip(xs, self.marks):                          # 깜빡임이 끝난 위치 표시
                if mk:
                    cv.circle(panel, (int(x), gy + gh - 6), 5,
                              (40, 170, 240) if mk == 2 else (255, 120, 60), -1)

        rate, inc = info["rate"], info["inc"]
        tx = gx + gw + 20
        items = [("EAR / 기준값 (최근 10초)  빨강 닫힘 · 초록 열림 · 주황 불완전 기준", (gx, h + 6), 14, (200, 200, 200)),
                 (f"분당 깜빡임  {'측정 중' if rate is None else f'{rate:.1f}회'}", (tx, h + 28), 20, (255, 255, 255)),
                 (f"불완전 비율  {'--' if inc is None else f'{inc * 100:.0f}%'}", (tx, h + 58), 20, (120, 220, 255)),
                 (f"전체 {info['total']}회 (불완전 {info['n_inc']}회)", (tx, h + 92), 16, (200, 200, 200)),
                 (f"처리 {info['proc_fps']:.0f} FPS · [{info['state']}] · m 그물망 {'켬' if info['mesh'] else '끔'}",
                  (tx, h + 120), 14, (160, 160, 160))]          # 패널은 frame 아래 → y 에 h 를 더함
        if info.get("flash"):
            items.append(("불완전 깜빡임" if info["flash"] == 2 else "깜빡임", (tx, h + 146), 18,
                          (40, 170, 240) if info["flash"] == 2 else (255, 140, 80)))
        out = np.vstack([frame, panel])
        if info.get("alert"):                                          # 위쪽 알림 띠
            cv.rectangle(out, (0, 0), (w, 44), (40, 40, 200), -1)
            items.append((info["alert"], (12, 10), 20, (255, 255, 255)))
        return put_texts(out, items)
