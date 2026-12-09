"""4번 왼쪽 카드: 큰 글자 두 덩어리 대신 '범위 막대 → 그래서 → 하지만' 흐름 (본문 12pt 규칙)"""
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

SRC, OUT = sys.argv[1], sys.argv[2]
prs = Presentation(SRC)
s = prs.slides[3]
get = lambda n: next(sh for sh in s.shapes if sh.name == n)
C = RGBColor.from_string
SCREEN, PAPER, DARK, MID, GRAY = "2E5C99", "A0B1C4", "152437", "36475D", "506074"

for n in ("key-value-1", "key-name-2", "key-value-2"):
    el = get(n)._element; el.getparent().remove(el)

# 1) 항목 이름: 3번과 같은 20pt 이름 하나만 (작은 회색 설명은 지움)
p = get("key-name-1").text_frame.paragraphs[0]
for r in [r for r in p.runs if r.font.size is not None and r.font.size < Pt(14)]:
    r._r.getparent().remove(r._r)
for br in p._p.findall(qn("a:br")):
    p._p.remove(br)


def flat(sh):
    st = sh._element.find(qn("p:style"))
    if st is not None:
        st.getparent().remove(st)
    return sh


def box(x, y, w, h, col, name, shape=MSO_SHAPE.RECTANGLE):
    b = flat(s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h)))
    b.fill.solid(); b.fill.fore_color.rgb = C(col); b.line.fill.background(); b.name = name
    return b


def text(x, y, w, h, runs, name, align=PP_ALIGN.LEFT):
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    t.name = name
    tf = t.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = align
    for tx, size, bold, col in runs:
        r = p.add_run(); r.text = tx
        r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = C(col)


# 2) 범위 막대: 0 ~ 35회 축 위에 사람별 범위(약 2 ~ 34회)와 평균(약 14회) 표시
X0, X1, Y = 0.95, 5.85, 3.72                           # 축 왼쪽·오른쪽 끝 x, 막대 y
sx = lambda v: X0 + (X1 - X0) * v / 35.0
box(X0, Y + 0.09, X1 - X0, 0.08, "DCE5F0", "range-track")                 # 0~35 바탕
box(sx(2), Y, sx(34) - sx(2), 0.26, SCREEN, "range-band")                  # 사람별 범위
box(sx(14.3) - 0.025, Y - 0.12, 0.05, 0.5, DARK, "range-mean")              # 평균 표시 선
text(sx(14.3) - 0.9, Y - 0.42, 1.8, 0.28, [("평균 약 14회", 10, False, GRAY)], "range-mean-label", PP_ALIGN.CENTER)
text(sx(2) - 0.4, Y + 0.32, 1.2, 0.4, [("약 2회", 17, True, DARK)], "range-min", PP_ALIGN.LEFT)
text(sx(34) - 1.0, Y + 0.32, 1.2, 0.4, [("약 34회", 17, True, DARK)], "range-max", PP_ALIGN.RIGHT)
text(X0, Y + 0.72, X1 - X0, 0.28, [("분당 깜빡임 · 같은 논문 25명", 10, False, GRAY)], "range-note", PP_ALIGN.CENTER)

# 3) 흐름 문장 (본문 12pt): 그래서 → 하지만
card = get("key-card")
cx = card.left / 914400 + 0.35
text(cx, 4.82, 5.1, 0.28, [("→ 횟수 하나로는 기준을 정하기 어렵다", 12, False, MID)], "flow-1")
text(cx, 5.12, 5.1, 0.28, [("그래서 ", 12, False, MID), ("얼마나 완전히 감는지", 12, True, DARK), ("를 봐야 하지만,", 12, False, MID)], "flow-2")
text(cx, 5.42, 5.1, 0.28, [("불완전 폐안은 지금까지 ", 12, False, MID), ("영상 판독 · 전용 장비", 12, True, DARK), ("로만 측정", 12, False, MID)], "flow-3")

# 4) 카드 아래 질문도 본문 규칙(12pt 굵게)으로
r = get("key-question").text_frame.paragraphs[0].runs[0]
r.font.size = Pt(12); r.font.bold = True
prs.save(OUT)
print("saved", OUT)
