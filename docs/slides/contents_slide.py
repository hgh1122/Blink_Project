"""2번 목차 슬라이드: 왼쪽 큰 CONTENTS + 번호 목록, 오른쪽 사선으로 자른 눈 사진 + 사선 띠"""
import sys
from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

SRC, OUT = sys.argv[1], sys.argv[2]
EYE = "/mnt/user-data/uploads/74792db6-image.png"     # 사용자가 준 눈 사진 (1110x500)
PNG = "contents_panel.png"

# ---------- 오른쪽 사진 패널 (투명 배경 PNG) ----------
X0, W_IN, H_IN, DPI = 8.35, 13.333 - 8.35, 7.5, 200
PW, PH = int(W_IN * DPI), int(H_IN * DPI)
SLANT = int(1.5 * DPI)                                 # 위→아래로 1.5인치 오른쪽으로 기울어진 왼쪽 변

eye = Image.open(EYE).convert("RGB")
ex, ey = 822, 240                                      # 눈동자 근처 중심
cw = int(eye.height * PW / PH)                         # 세로를 다 쓰는 폭
cx = min(max(ex - cw // 2 + 60, 0), eye.width - cw)    # 눈이 사선 안쪽(오른쪽)에 오도록 살짝 밀기
photo = eye.crop((cx, 0, cx + cw, eye.height)).resize((PW, PH), Image.LANCZOS)

panel = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
mask = Image.new("L", (PW, PH), 0)
ImageDraw.Draw(mask).polygon([(0, 0), (PW, 0), (PW, PH), (SLANT, PH)], fill=255)
panel.paste(photo, (0, 0), mask)

over = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
d = ImageDraw.Draw(over)
bands = [(0.70, 0.80, (231, 242, 255, 225)),          # 연하늘 E7F2FF
         (0.80, 0.90, (143, 173, 209, 235)),          # 하늘 8FADD1
         (0.90, 1.30, (54, 71, 93, 245))]             # 회청 36475D
for a, b, col in bands:
    xa, xb = int(PW * a), int(PW * b)
    d.polygon([(xa, 0), (xb, 0), (xb + SLANT, PH), (xa + SLANT, PH)], fill=col)
over.putalpha(Image.composite(over.getchannel("A"), Image.new("L", (PW, PH), 0), mask))
panel = Image.alpha_composite(panel, over)
panel.save(PNG)

# ---------- 슬라이드 ----------
prs = Presentation(SRC)
s = prs.slides[1]
for sh in list(s.shapes):
    sh._element.getparent().remove(sh._element)
s.shapes.add_picture(PNG, Inches(X0), 0, Inches(W_IN), Inches(H_IN)).name = "contents-eye-photo"


def tb(x, y, w, h, runs, name):
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    t.name = name
    tf = t.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.word_wrap = True                               # 줄바꿈 없음이면 상자가 글자 크기로 줄어 가운데로 감
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT                       # 마스터 기본값(가운데)을 덮어씀
    for text, size, bold, col in runs:
        r = p.add_run(); r.text = text
        r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = RGBColor.from_string(col)
    return t


tb(1.25, 1.15, 6.8, 1.3, [("CONTENTS", 66, True, "152437")], "contents-title")
items = ["문제 제기", "목표와 차별점", "시스템 구조와 알고리즘", "어려웠던 점과 해결", "성능 검증", "시연과 한계"]
for k, t in enumerate(items):
    tb(1.35, 2.85 + k * 0.62, 6.0, 0.45,
       [(f"{k + 1:02d}", 20, True, "8FADD1"), ("    " + t, 20, False, "36475D")], f"contents-item-{k + 1}")
s.notes_slide.notes_text_frame.text = "발표는 문제 제기, 목표, 구조, 어려웠던 점, 성능, 시연과 한계 순서로 진행합니다."
prs.save(OUT)
print("saved", OUT)
