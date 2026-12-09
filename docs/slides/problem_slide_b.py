"""3번 문제 제기 (B안 변형): 왼쪽 그래프 + 오른쪽 핵심 수치 카드, 카드 오른쪽 위에 원형 사진"""
import sys
from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

SRC, OUT = sys.argv[1], sys.argv[2]
PHOTO = "/mnt/user-data/uploads/df6b389a-image.png"   # 사용자가 준 사진 (640x426)
CIRCLE = "problem_photo_circle.png"

# ---------- 원형 사진 (테두리 하늘색 링) ----------
src = Image.open(PHOTO).convert("RGB")
cx, cy, side = 318, 205, 360                           # 사람 + 노트북이 들어가는 정사각형
sq = src.crop((cx - side // 2, cy - side // 2, cx + side // 2, cy + side // 2))
N, SS = 700, 4                                         # 최종 크기, 가장자리 매끄럽게 하려고 4배로 그렸다 줄임
big = sq.resize((N * SS, N * SS), Image.LANCZOS).convert("RGBA")
mask = Image.new("L", (N * SS, N * SS), 0)
ring = 14 * SS
ImageDraw.Draw(mask).ellipse((0, 0, N * SS - 1, N * SS - 1), fill=255)
out = Image.new("RGBA", (N * SS, N * SS), (0, 0, 0, 0))
out.paste(big, (0, 0), mask)
d = ImageDraw.Draw(out)
d.ellipse((0, 0, N * SS - 1, N * SS - 1), outline=(255, 255, 255, 255), width=ring)          # 흰 테두리
d.ellipse((ring, ring, N * SS - 1 - ring, N * SS - 1 - ring), outline=(143, 173, 209, 255), width=ring // 2)
out.resize((N, N), Image.LANCZOS).save(CIRCLE)

# ---------- 슬라이드 ----------
prs = Presentation(SRC)
s = prs.slides[2]
right = [sh for sh in s.shapes if not sh.is_placeholder and sh.left >= Inches(7.8) and sh.top < Inches(6.0)]
for sh in right:                                        # 예전 오른쪽 카드 지움 (왼쪽 그래프·출처는 둠)
    sh._element.getparent().remove(sh._element)

C = RGBColor.from_string


def flat(sh):
    st = sh._element.find(qn("p:style"))
    if st is not None:
        st.getparent().remove(st)
    return sh


def rect(x, y, w, h, fill, name):
    r = flat(s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)))
    r.fill.solid(); r.fill.fore_color.rgb = C(fill); r.line.fill.background(); r.name = name
    return r


def text(x, y, w, h, runs, name, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    t.name = name
    tf = t.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]; p.alignment = align
    for tx, size, bold, col in runs:
        r = p.add_run(); r.text = tx
        r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = C(col)
    return t


def badge(x, y, n, col, name):
    b = flat(s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(0.26), Inches(0.26)))
    b.fill.solid(); b.fill.fore_color.rgb = C(col); b.line.color.rgb = C("FFFFFF"); b.name = name
    tf = b.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = str(n); r.font.size = Pt(10); r.font.bold = True; r.font.color.rgb = C("FFFFFF")


X, Y, W, H = 7.93, 2.45, 5.0, 3.45                      # 핵심 수치 카드
rect(X, Y, W, H, "F2F6FB", "key-card")
text(X + 0.35, Y + 0.22, 3.0, 0.3, [("핵심 수치", 12, True, "6E93C6")], "key-label")

rows = [(1, "6E93C6", "분당 깜빡임", "14.9  vs  13.6", "152437", "회/분  ·  차이 없음 (p = 0.58)", "506074"),
        (2, "2E5C99", "불완전 깜빡임", "7.0%  vs  4.3%", "2E5C99", "화면이 약 1.6배 (p = 0.02)", "2E5C99")]
for k, (n, bc, lab, big, bigc, sub, subc) in enumerate(rows):
    y = Y + 0.65 + k * 1.05
    badge(X + 0.35, y + 0.04, n, bc, f"badge-{n}")
    text(X + 0.72, y, 3.0, 0.3, [(lab, 12, False, "36475D"), ("   화면  vs  종이", 9, False, "8A97A8")], f"key-name-{n}")
    text(X + 0.72, y + 0.3, 3.2, 0.45, [(big, 24, True, bigc)], f"key-value-{n}")
    text(X + 0.72, y + 0.72, 3.4, 0.25, [(sub, 10.5, n == 2, subc)], f"key-sub-{n}")

ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(X + 0.35), Inches(Y + 2.82), Inches(X + W - 0.35), Inches(Y + 2.82))
ln.line.color.rgb = C("C9DBF0"); ln.line.width = Pt(1); ln.name = "key-divider"
text(X + 0.35, Y + 2.92, W - 0.7, 0.4,
     [("→ 문제는 몇 번이 아니라 ", 12.5, False, "36475D"), ("얼마나 완전히 감느냐", 12.5, True, "152437")], "key-conclusion")

D = 1.7                                                  # 원형 사진: 카드 오른쪽 위 모서리에 걸치게 (슬라이드 안쪽)
s.shapes.add_picture(CIRCLE, Inches(13.2 - D), Inches(Y - D * 0.45), Inches(D), Inches(D)).name = "photo-circle"

prs.save(OUT)
print("saved", OUT)
