"""3번 왼쪽 그래프를 논문 원본 Figure 1(Chu 2014, Wiley 제공 이미지)로 교체"""
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn

SRC, OUT, FIG = sys.argv[1], sys.argv[2], "chu2014_fig1.jpg"
C = RGBColor.from_string
prs = Presentation(SRC)
s = prs.slides[2]
for sh in list(s.shapes):                               # 왼쪽 임시 그래프·표시·출처 지움
    if not sh.is_placeholder and sh.left < Inches(7.8):
        sh._element.getparent().remove(sh._element)


def flat(sh):
    st = sh._element.find(qn("p:style"))
    if st is not None:
        st.getparent().remove(st)
    return sh


def text(x, y, w, h, runs, name, align=PP_ALIGN.LEFT):
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    t.name = name
    tf = t.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]; p.alignment = align
    for tx, size, bold, col in runs:
        r = p.add_run(); r.text = tx
        r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = C(col)


X, Y, W = 0.5, 2.25, 7.05
text(X, Y, W, 0.3, [("같은 글을 20분 동안 화면과 종이로 읽었을 때, ", 12, False, "36475D"),
                    ("1분마다 잰 깜빡임 횟수", 12, True, "152437")], "fig-label")
card = flat(s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(X), Inches(Y + 0.4), Inches(W), Inches(3.32)))
card.fill.solid(); card.fill.fore_color.rgb = C("FFFFFF")
card.line.color.rgb = C("C9DBF0"); card.line.width = Pt(1); card.name = "fig-card"
fw = W - 0.3
pic = s.shapes.add_picture(FIG, Inches(X + 0.15), Inches(Y + 0.55), Inches(fw))
pic.name = "chu2014-figure1"
b = flat(s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(X - 0.12), Inches(Y + 0.28), Inches(0.26), Inches(0.26)))
b.fill.solid(); b.fill.fore_color.rgb = C("6E93C6"); b.line.color.rgb = C("FFFFFF"); b.name = "badge-1"
tf = b.text_frame
tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
r = p.add_run(); r.text = "1"; r.font.size = Pt(10); r.font.bold = True; r.font.color.rgb = C("FFFFFF")
text(X, Y + 3.8, W, 0.3, [("■ Computer(화면)  ○ Hardcopy(종이)  —  20분 내내 두 선이 오차 막대 안에서 겹침 → ", 10.5, False, "506074"),
                           ("횟수 차이 없음", 10.5, True, "152437")], "fig-caption")
text(0.47, 6.45, 12.4, 0.22,
     [("그림: Chu, Rosenfield, Portello. Blink patterns. Optom Vis Sci 91(3), 2014, Figure 1 (평균 ± SEM, Wiley)  ·  "
       "같은 경향: Argilés 외, IOVS 2015 (50명)", 8, False, "8A97A8")], "source", align=PP_ALIGN.RIGHT)
for sh in list(s.shapes):                               # 오른쪽 카드 밑 예전 출처 줄이 남아 있으면 지움
    if sh.has_text_frame and sh.name != "source" and sh.text_frame.text.startswith("Chu, Rosenfield"):
        sh._element.getparent().remove(sh._element)
prs.save(OUT)
print("saved", OUT)
