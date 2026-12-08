"""시스템 구조 슬라이드용 단계별 작은 그림 5장 (저장소 루트에서 실행)
    python docs/figures/slides_ko/make_arch_tiles.py
"""
import sys
from pathlib import Path
import numpy as np
import cv2 as cv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.face_eye import FaceEyeDetector, RIGHT_EYE, LEFT_EYE

OUT = Path(__file__).parent
for name in ("Malgun Gothic", "Noto Sans CJK KR", "Noto Sans CJK JP"):
    if any(name == f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False
ORANGE, BLUE, DARK, GRAY = "#E8A33D", "#4FA3E0", "#262626", "#707070"
TW, TH = 600, 460                                     # 타일 크기 (가로:세로 = 1.3)


def save(img_bgr, name):
    cv.imwrite(str(OUT / name), img_bgr)


def crop_center(img, cx, cy, w, h):
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    return img[max(0, y0):y0 + h, max(0, x0):x0 + w]


cap = cv.VideoCapture(str(ROOT / "data/talking_face/talkingFace/talking.avi"))
det = FaceEyeDetector(blendshapes=False)
frame = out = None
for i in range(60):                                   # 앞쪽 몇 프레임으로 추적을 안정시키고 60번째 사용
    ok, f = cap.read()
    o = det.detect(f, i * 40)
    if o is not None:
        frame, out = f, o
pts = out["all"]
cx, cy = pts[:, 0].mean(), pts[:, 1].mean()
fw = (pts[:, 0].max() - pts[:, 0].min()) * 1.7
fh = fw * TH / TW

# 1. 웹캠 입력 (원본)
t1 = cv.resize(crop_center(frame, cx, cy, int(fw), int(fh)), (TW, TH))
save(t1, "arch1_input.png")

# 2. 얼굴 랜드마크 478점
m = frame.copy()
for x, y in pts:
    cv.circle(m, (int(x), int(y)), 1, (255, 255, 255), -1, cv.LINE_AA)
for x, y in np.vstack([out["right"], out["left"]]):
    cv.circle(m, (int(x), int(y)), 2, (61, 163, 232), -1, cv.LINE_AA)   # 눈 점은 주황(BGR)
save(cv.resize(crop_center(m, cx, cy, int(fw), int(fh)), (TW, TH)), "arch2_landmarks.png")

# 3. EAR: 한쪽 눈 확대 + 세로 2개(파랑)·가로 1개(주황)
eye = out["right"]
ex, ey = eye[:, 0].mean(), eye[:, 1].mean()
ew = (eye[:, 0].max() - eye[:, 0].min()) * 1.9
S = 8                                                  # 확대 배율 (선을 매끄럽게 그리려고 먼저 키움)
big = cv.resize(crop_center(frame, ex, ey, int(ew), int(ew * TH / TW)), None, fx=S, fy=S,
                interpolation=cv.INTER_CUBIC)
x0, y0 = int(ex - ew / 2), int(ey - ew * TH / TW / 2)
P = [((x - x0) * S, (y - y0) * S) for x, y in eye]    # p1..p6 → 확대 좌표
ip = lambda q: (int(q[0]), int(q[1]))
cv.line(big, ip(P[0]), ip(P[3]), (61, 163, 232), 6, cv.LINE_AA)      # p1-p4 가로
cv.line(big, ip(P[1]), ip(P[5]), (224, 163, 79), 6, cv.LINE_AA)      # p2-p6 세로
cv.line(big, ip(P[2]), ip(P[4]), (224, 163, 79), 6, cv.LINE_AA)      # p3-p5 세로
for q in P:
    cv.circle(big, ip(q), 12, (255, 255, 255), -1, cv.LINE_AA)
    cv.circle(big, ip(q), 12, (40, 40, 40), 2, cv.LINE_AA)
save(cv.resize(big, (TW, TH), interpolation=cv.INTER_AREA), "arch3_ear.png")

# 4. 상태 머신: 깜빡임 한 번의 EAR 곡선과 열림/닫힘 구간
t = np.linspace(0, 1.0, 200)
r = 1 - 0.92 * np.exp(-((t - 0.45) / 0.075) ** 2)
fig, ax = plt.subplots(figsize=(3.0, 2.3), dpi=200)
ax.axhline(0.75, color=GRAY, ls=":", lw=1)
ax.axhline(0.80, color=GRAY, ls=":", lw=1)
ax.plot(t, r, color=DARK, lw=2)
c0, c1 = t[np.argmax(r < 0.75)], t[len(r) - 1 - np.argmax(r[::-1] < 0.80)]
ax.axvspan(c0, c1, color=BLUE, alpha=0.18)
ax.text(0.12, 0.52, "열림", ha="center", fontsize=12, color=DARK)
ax.text((c0 + c1) / 2, 1.08, "닫힘", ha="center", fontsize=12, color=BLUE, fontweight="bold")
ax.text(0.82, 0.52, "열림", ha="center", fontsize=12, color=DARK)
ax.annotate("최소 = 깊이", xy=(0.45, 0.08), xytext=(0.66, 0.2), fontsize=10, color=ORANGE,
            arrowprops=dict(arrowstyle="->", color=ORANGE))
ax.set_ylim(-0.02, 1.2)
ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values():
    s.set_visible(False)
fig.tight_layout(pad=0.3)
fig.savefig(OUT / "_tmp4.png")
plt.close(fig)
im = Image.open(OUT / "_tmp4.png").convert("RGB").resize((TW, TH))
im.save(OUT / "arch4_state.png")
(OUT / "_tmp4.png").unlink()

# 5. 통계·알림: 실시간 화면의 위 알림 띠 + 아래 패널
ui = cv.imread(str(ROOT / "docs/figures/slides/ui_example_alert_mesh.png"))
h, w = ui.shape[:2]
band = ui[0:40]
panel = ui[h - 180:h]
t5 = np.vstack([band, np.full((12, w, 3), 255, np.uint8), panel])
save(cv.resize(t5, (TW, int(TW * t5.shape[0] / w))), "arch5_stats.png")
print("tiles saved")
