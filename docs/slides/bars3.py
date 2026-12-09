"""3번 핵심 수치 카드: 숫자 글자 대신 화면·종이 가로 막대 2개씩 (막대 끝에 값)"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

prs = Presentation("demo_problem2.pptx")
s = prs.slides[2]
get = lambda n: next(sh for sh in s.shapes if sh.name == n)
C = RGBColor.from_string

for n in ("key-value-1", "key-value-2"):                 # 숫자 글자 지움
    el = get(n)._element; el.getparent().remove(el)
for n in ("key-name-1", "key-name-2"):                   # 이름 아래 '화면 vs 종이' 작은 글자는 막대 라벨로 대신함
    p = get(n).text_frame.paragraphs[0]
    for r in [r for r in p.runs if r.font.size is not None and r.font.size < Pt(14)]:
        r._r.getparent().remove(r._r)
    for br in p._p.findall(qn("a:br")):
        p._p.remove(br)


def flat(sh):
    st = sh._element.find(qn("p:style"))
    if st is not None:
        st.getparent().remove(st)
    return sh


def text(x, y, w, h, t, size, bold, col, name, align=PP_ALIGN.LEFT):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = t
    r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = C(col)


def bars(x, y, max_w, vmax, rows, tag):
    """rows: [(라벨, 값, 표시글자, 막대색, 글자색, 굵게)] → 한 줄에 라벨 · 막대 · 값"""
    for k, (lab, v, shown, bc, tc, b) in enumerate(rows):
        yy = y + k * 0.42
        text(x, yy, 0.5, 0.32, lab, 12, False, "506074", f"{tag}-label-{k+1}")
        w = max_w * v / vmax
        bar = flat(s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + 0.55), Inches(yy + 0.03), Inches(w), Inches(0.26)))
        bar.fill.solid(); bar.fill.fore_color.rgb = C(bc); bar.line.fill.background(); bar.name = f"{tag}-bar-{k+1}"
        text(x + 0.55 + w + 0.1, yy - 0.04, 1.3, 0.4, shown, 20 if b else 17, b, tc, f"{tag}-value-{k+1}")


SCREEN, PAPER = "2E5C99", "A0B1C4"
n1 = get("key-name-1")
bars(8.28, n1.top / 914400 + 0.55, 1.15, 15.0,
     [("화면", 14.9, "14.9회", SCREEN, "152437", True), ("종이", 13.6, "13.6회", PAPER, "506074", False)], "rate")
n2 = get("key-name-2")
bars(8.28, n2.top / 914400 + 0.55, 2.9, 7.0,
     [("화면", 7.02, "7.0%", SCREEN, "152437", True), ("종이", 4.33, "4.3%", PAPER, "506074", False)], "incomplete")
prs.save("demo_v2.pptx")
print("saved")
