import copy
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from PIL import Image

FIG = "/home/claude/v4/repo/docs/figures/"
FONT = "Malgun Gothic"
NAVY, MID, SUB = RGBColor(0x15, 0x24, 0x37), RGBColor(0x36, 0x47, 0x5D), RGBColor(0x50, 0x60, 0x74)
LIGHT, PALE, CARD = RGBColor(0x8F, 0xAD, 0xD1), RGBColor(0xA0, 0xB1, 0xC4), RGBColor(0xE7, 0xF0, 0xFA)
WHITE, ORANGE, RED = RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0xD9, 0x82, 0x2B), RGBColor(0xC0, 0x39, 0x2B)
GRAYTXT = RGBColor(0x7A, 0x86, 0x96)

prs = Presentation("base.pptx")
S = prs.slides
W, H = prs.slide_width, prs.slide_height          # 20 x 11.25 in

FOOTER = "KUNSAN NATIONAL UNIV.  ·  COMPUTER VISION TERM PROJECT"


def set_fonts(el):
    """모든 run 의 글꼴을 맑은 고딕으로 (Canva 전용 글꼴은 다른 PC 에 없음)"""
    for tag in ("a:latin", "a:ea", "a:cs"):
        for f in el.iter(qn(tag)):
            f.set("typeface", FONT)


def text(slide, x, y, w, h, paras, anchor="t", name=None):
    """paras: [(runs, align, space_after)] , runs: [(text, size, bold, color)]"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    for i, item in enumerate(paras):
        runs, align, after = (item + (None, None))[:3] if isinstance(item, tuple) else (item, None, None)
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align or "l"]
        if after:
            p.space_after = Pt(after)
        for t, size, bold, color in runs:
            r = p.add_run()
            r.text = t
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.color.rgb = color
            r.font.name = FONT
            rPr = r._r.get_or_add_rPr()
            ea = rPr.find(qn("a:ea"))
            if ea is None:
                ea = rPr.makeelement(qn("a:ea"), {})
                rPr.append(ea)
            ea.set("typeface", FONT)
    return tb


K = 1.3   # 20인치 슬라이드라 글자를 키움


def R(t, size=20, bold=False, color=MID, raw=False):
    return (t, size if raw else round(size * K), bold, color)


def box(slide, x, y, w, h, fill=CARD, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    return s


def pic(slide, path, x, y, w=None, h=None, name=None):
    im = Image.open(path)
    ar = im.height / im.width
    if w and not h:
        h = w * ar
    elif h and not w:
        w = h / ar
    p = slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        p.name = name
    return p, w, h


def frame(slide):
    """복제한 슬라이드에서 위아래 띠·바닥 글자만 남기고 지움"""
    keep = []
    for sh in list(slide.shapes):
        if sh.shape_type == 6 and (sh.top < Inches(0.5) or sh.top > Inches(10.5)):
            keep.append(sh)
            continue
        if sh.has_text_frame and "REALLYGREAT" in sh.text_frame.text:
            footer(sh)
            continue
        sh._element.getparent().remove(sh._element)


def footer(sh):
    r = sh.text_frame.paragraphs[0].runs[0]
    for extra in sh.text_frame.paragraphs[0].runs[1:]:
        extra._r.getparent().remove(extra._r)
    r.text = FOOTER
    sh.width = Inches(8)
    sh.text_frame.word_wrap = False
    set_fonts(sh._element)


def header(slide, num, title, msg):
    text(slide, 1.0, 0.7, 18.0, 1.0, [([R(num + "  ", 50, True, PALE, True), R(title, 50, True, NAVY, True)], "c")],
         anchor="m", name="Title")
    if msg:
        b = box(slide, 1.5, 1.9, 17.0, 0.95, fill=CARD, name="Message band")
        text(slide, 1.5, 1.9, 17.0, 0.95, [([R(msg, 30, True, MID, True)], "c")], anchor="m", name="Message")


def source(slide, t):
    text(slide, 1.0, 10.0, 18.0, 0.45, [([R(t, 15, False, GRAYTXT, True)], "r")], name="Source")


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t


def replace_runs(sh, new):
    """도형 안 첫 run 만 남기고 글자 바꾸기 (서식 유지)"""
    tf = sh.text_frame
    p0 = tf.paragraphs[0]
    for p in tf.paragraphs[1:]:
        p._p.getparent().remove(p._p)
    for r in p0.runs[1:]:
        r._r.getparent().remove(r._r)
    p0.runs[0].text = new
    set_fonts(sh._element)


# ===================== 1. 표지 =====================
s = S[0]
for sh in s.shapes:
    if not sh.has_text_frame:
        continue
    t = sh.text_frame.text
    if t.startswith("다양한"):
        replace_runs(sh, "컴퓨터 비전 기말 대체 텀프로젝트")
    elif t.startswith("쉽고"):
        replace_runs(sh, "화면 사용 중")
    elif t.startswith("PRESENTATION"):
        replace_runs(sh, "눈 깜빡임 모니터")
    elif t.startswith("발표자"):
        replace_runs(sh, "발표자 : 한건희  (컴퓨터정보공학과)")
        sh.left = Inches(13.4); sh.width = Inches(6.1)
        sh.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
    elif "REALLYGREAT" in t:
        footer(sh)
for sh in s.shapes:
    if sh.has_text_frame and sh.text_frame.text == "눈 깜빡임 모니터":
        sh.text_frame.paragraphs[0].runs[0].font.size = Pt(88)
text(s, 3.0, 7.75, 14.0, 0.6, [([R("웹캠으로 재는 분당 깜빡임 횟수와 불완전 깜빡임 비율", 26, False, SUB)], "c")],
     name="Subtitle")
notes(s, "안녕하세요. 웹캠으로 화면 사용 중 깜빡임을 재는 프로그램을 만든 한건희입니다.")

# ===================== 2. 목차 =====================
s = S[1]
toc = ["문제 제기", "목표와 차별점", "시스템 구조와 알고리즘", "어려웠던 점과 해결", "성능 검증", "시연과 한계"]
left_items = []
for sh in list(s.shapes):
    if sh.left > Inches(13.5) and sh.top > Inches(3.5):           # 오른쪽 열(7~12) 지움
        sh._element.getparent().remove(sh._element)
        continue
    if sh.has_text_frame and "REALLYGREAT" in sh.text_frame.text:
        footer(sh)
    elif sh.has_text_frame and sh.text_frame.text == "목차":
        set_fonts(sh._element)
    elif sh.has_text_frame and sh.left > Inches(8.5) and sh.top > Inches(3.5):
        left_items.append(sh)
left_items.sort(key=lambda z: z.top)
for sh, t in zip(left_items, toc):
    replace_runs(sh, t)
    sh.width = Inches(6.5)
    sh.text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT
    sh.text_frame.paragraphs[0].runs[0].font.size = Pt(30)
    sh.text_frame.word_wrap = True
for sh in s.shapes:                                                  # 번호 글꼴 통일
    set_fonts(sh._element)
notes(s, "발표는 문제 제기, 목표, 구조, 어려웠던 점, 성능, 시연 순서로 진행합니다.")

# ===================== 3~13: 내용 슬라이드 =====================
for i in range(2, 13):
    frame(S[i])
frame(S[14])

# --- 3. 문제 제기 ---
s = S[2]
header(s, "01", "문제 제기", "화면을 볼 때, 깜빡임은 횟수보다 ‘덜 감기는’ 것이 달라진다")


def bar_chart(slide, x, y, w, h, title, vals, fmt, name):
    cd = CategoryChartData()
    cd.categories = ["종이", "화면"]
    cd.add_series(title, vals)
    gf = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    gf.name = name
    ch = gf.chart
    ch.has_legend = False
    ch.has_title = True
    ch.chart_title.text_frame.text = title
    tp = ch.chart_title.text_frame.paragraphs[0]
    tp.runs[0].font.size = Pt(22); tp.runs[0].font.bold = True; tp.runs[0].font.color.rgb = MID
    tp.runs[0].font.name = FONT
    plot = ch.plots[0]
    plot.gap_width = 70
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = fmt; dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(22); dl.font.bold = True; dl.font.color.rgb = NAVY; dl.font.name = FONT
    ser = plot.series[0]
    for idx, col in enumerate([PALE, MID]):
        pt = ser.points[idx]
        pt.format.fill.solid(); pt.format.fill.fore_color.rgb = col
    va = ch.value_axis
    va.visible = False
    va.has_major_gridlines = False
    va.minimum_scale = 0
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(20); ca.tick_labels.font.color.rgb = MID; ca.tick_labels.font.name = FONT
    ca.format.line.color.rgb = PALE
    ca.has_major_gridlines = False
    return ch


c1 = bar_chart(s, 1.3, 3.2, 5.6, 5.9, "분당 깜빡임 (회)", (13.6, 14.9), '0.0', "Chart blink rate")
c1.value_axis.maximum_scale = 18
c2 = bar_chart(s, 7.2, 3.2, 5.6, 5.9, "불완전 깜빡임 비율", (4.33, 7.02), '0.0"%"', "Chart incomplete")
c2.value_axis.maximum_scale = 8.5
text(s, 1.3, 9.15, 5.6, 0.5, [([R("차이 없음 (p = 0.58)", 18, False, SUB)], "c")], name="Note rate")
text(s, 7.2, 9.15, 5.6, 0.5, [([R("화면이 약 1.6배 (p = 0.02)", 18, True, ORANGE)], "c")], name="Note inc")
box(s, 13.5, 3.6, 5.3, 5.5, fill=CARD, name="Point card")
text(s, 13.95, 3.95, 4.5, 5.0, [
    ([R("같은 글을 20분 동안", 20, False, SUB)], "l", 2),
    ([R("화면과 종이로 읽었을 때", 20, False, SUB)], "l", 16),
    ([R("횟수는 같지만", 24, True, NAVY)], "l", 2),
    ([R("불완전 깜빡임은 화면에서 더 많다", 24, True, ORANGE)], "l", 22),
    ([R("그런데 불완전 깜빡임은 지금까지 영상 판독·전용 장비로만 측정", 18, False, SUB)], "l", 10),
    ([R("→ 일반 웹캠으로 실시간 측정", 22, True, MID)], "l"),
], name="Point text")
source(s, "Chu, Rosenfield, Portello. Optom Vis Sci 2014 (25명)  ·  같은 경향: Argilés 외, IOVS 2015 (50명)")
notes(s, "화면으로 읽을 때와 종이로 읽을 때 깜빡임 횟수는 거의 같았지만, 끝까지 감지 않는 불완전 깜빡임은 화면에서 더 많았다는 연구가 있습니다. "
         "다른 연구팀의 50명 실험에서도 화면 읽기에서만 불완전 비율이 늘었습니다. 그런데 이걸 재려면 지금까지는 사람이 영상을 판독하거나 전용 장비가 필요했습니다. "
         "그래서 일반 웹캠으로 실시간으로 재는 프로그램을 만들었습니다.\n"
         "[질문 대비] 증상과의 상관은 연구마다 다름(Chu 2014는 유의하지 않음) → 진단이 아니라 측정·휴식 권유 도구.")

# --- 4. 목표와 차별점 ---
s = S[3]
header(s, "02", "목표와 차별점", "횟수만 세던 웹캠 측정을 ‘얼마나 완전히’까지 넓힌다")
rows = [
    ("", "기존 웹캠 깜빡임 측정", "이 프로젝트"),
    ("측정 지표", "분당 깜빡임 횟수", "분당 횟수 + 불완전 깜빡임 비율"),
    ("깜빡임 정의", "눈이 완전히 감겨야 1회", "감긴 깊이(최소 EAR ÷ 평소 EAR)로 완전/불완전 구분"),
    ("사람별 차이", "다루지 않음", "평소 눈 크기 자동 보정"),
    ("정확도 검증", "보고 없음", "공개 데이터 3종에서 정밀도·재현율"),
    ("사용 흐름", "켜면 바로 측정", "얼굴 가이드 → 보정 → 감지 ↔ 일시정지 → 분석"),
]
tb = s.shapes.add_table(len(rows), 3, Inches(1.5), Inches(3.3), Inches(17.0), Inches(6.0))
tb.name = "Comparison table"
t = tb.table
t.columns[0].width = Inches(3.2); t.columns[1].width = Inches(5.6); t.columns[2].width = Inches(8.2)
for ri, row in enumerate(rows):
    t.rows[ri].height = Inches(0.95)
    for ci, val in enumerate(row):
        cell = t.cell(ri, ci)
        cell.fill.solid()
        if ri == 0:
            cell.fill.fore_color.rgb = MID if ci == 2 else (PALE if ci == 1 else WHITE)
        else:
            cell.fill.fore_color.rgb = CARD if ci == 2 else WHITE
        tf = cell.text_frame
        tf.text = val
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.25)
        p = tf.paragraphs[0]
        r = p.runs[0] if p.runs else p.add_run()
        r.font.name = FONT
        r.font.size = Pt(25 if ri == 0 else 24)
        r.font.bold = ri == 0 or ci == 0 or ci == 2
        r.font.color.rgb = WHITE if (ri == 0 and ci == 2) else (NAVY if ci == 2 else (MID if ci == 0 else SUB))
set_fonts(tb._element)
source(s, "기존 웹캠 측정 예: Real-Time Blink Detection as an Indicator of CVS in Real-Life Settings, IJERPH 2023")
notes(s, "웹캠으로 깜빡임을 재는 연구는 이미 있지만 횟수만 셌고, 눈이 완전히 감겨야 깜빡임으로 쳐서 불완전 깜빡임은 셀 수 없었습니다. "
         "저희는 감긴 깊이로 완전과 불완전을 나누고, 사람마다 다른 눈 크기를 보정하고, 공개 데이터로 정확도를 검증했습니다. 진단 도구가 아니라 측정과 휴식 알림 도구입니다.")

# --- 5. 시스템 구조 ---
s = S[4]
header(s, "03", "시스템 구조", "웹캠 한 대로, 프레임마다 5단계를 실시간 처리")
steps = [("웹캠 입력", "640×480\n읽기 스레드 · 거울 반전"),
         ("얼굴 랜드마크", "MediaPipe 478점\nFace Landmarker"),
         ("눈 개방도 EAR", "눈마다 6점\n세로 거리 ÷ 가로 거리"),
         ("깜빡임 상태 머신", "열림 → 닫힘 → 열림\n깊이로 완전/불완전"),
         ("통계 · 알림", "분당 횟수 · 불완전 %\n휴식 알림 · 분석 화면")]
bw, gap, x0, y0 = 3.05, 0.55, 1.05, 3.6
for k, (a, b) in enumerate(steps):
    x = x0 + k * (bw + gap)
    hi = k == 3
    box(s, x, y0, bw, 3.2, fill=MID if hi else CARD, name=f"Step {k+1}")
    text(s, x + 0.15, y0 + 0.35, bw - 0.3, 0.5, [([R(f"{k+1}", 22, True, WHITE if hi else LIGHT)], "c")], name=f"Step num {k+1}")
    text(s, x + 0.15, y0 + 0.95, bw - 0.3, 0.7, [([R(a, 17, True, WHITE if hi else NAVY)], "c")], name=f"Step title {k+1}")
    text(s, x + 0.15, y0 + 1.75, bw - 0.3, 1.3, [([R(ln, 14, False, WHITE if hi else SUB)], "c") for ln in b.split("\n")],
         name=f"Step desc {k+1}")
    if k < 4:
        ar = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + bw + 0.1), Inches(y0 + 1.35), Inches(0.35), Inches(0.5))
        ar.fill.solid(); ar.fill.fore_color.rgb = LIGHT; ar.line.fill.background(); ar.name = f"Arrow {k+1}"
# 수업 연결
chips = [("6장 비전 에이전트", "상태 머신으로 깜빡임·화면 흐름 판정"),
         ("8장 CNN", "눈 열림/닫힘 CNN 직접 학습 → 비교 실험"),
         ("10장 동적 비전", "얼굴 그물망 위에서 '판정'까지 확장")]
for k, (a, b) in enumerate(chips):
    x = 1.05 + k * 6.05
    box(s, x, 7.45, 5.75, 1.75, fill=WHITE, line=PALE, name=f"Course {k+1}")
    text(s, x + 0.3, 7.65, 5.2, 0.5, [([R(a, 20, True, MID)], "l")], name=f"Course title {k+1}")
    text(s, x + 0.3, 8.25, 5.2, 0.8, [([R(b, 17, False, SUB)], "l")], name=f"Course desc {k+1}")
text(s, 1.05, 6.95, 10, 0.45, [([R("수업 내용과의 연결", 18, True, LIGHT)], "l")], name="Course label")
notes(s, "웹캠 영상을 받아 MediaPipe로 얼굴 점 478개를 찾고, 눈마다 6개 점으로 눈 개방도 EAR을 계산합니다. "
         "상태 머신이 열림-닫힘-열림을 보고 깜빡임 1회를 판정하고, 감긴 깊이로 완전과 불완전을 나눕니다. 마지막으로 최근 통계를 보여 주고 휴식을 알립니다. "
         "10장 얼굴 그물망 실습은 점을 그리는 데서 끝나지만, 저희는 그 위에서 깜빡임을 판정하고 검증까지 했습니다.")

# --- 6. 핵심 알고리즘 ---
s = S[5]
header(s, "03", "핵심 알고리즘", "EAR이 평소의 몇 %까지 내려갔는가로 완전/불완전을 나눈다")
p, w, h = pic(s, FIG + "face_eye_points.png", 1.0, 3.3, w=8.3, name="Eye points")
box(s, 1.0, 3.3 + h + 0.35, 8.3, 9.3 - (3.3 + h + 0.35), fill=CARD, name="Formula card")
text(s, 1.35, 3.3 + h + 0.6, 7.7, 3.0, [
    ([R("EAR = (|p2−p6| + |p3−p5|) ÷ (2 × |p1−p4|)", 23, True, NAVY, True)], "l", 12),
    ([R("깊이 = 깜빡임 중 최소 EAR ÷ 평소 EAR", 23, True, NAVY, True)], "l", 12),
    ([R("깊이 < 35% → 완전  ·  ≥ 35% → ", 22, False, SUB, True), R("불완전", 22, True, ORANGE, True)], "l", 8),
    ([R("평소 EAR = 시작 직후 3초 보정 (사람별)", 20, False, SUB, True)], "l"),
], name="Formula text")
p, w2, h2 = pic(s, FIG + "grid_s1_blink_depth.png", 9.9, 3.3, w=9.1, name="Depth figure")
text(s, 9.9, 3.3 + h2 + 0.15, 9.1, 0.5, [([R("사람이 직접 본 깜빡임 92회: 깊이로 완전(파랑)·불완전(주황)이 갈림", 16, False, SUB)], "c")],
     name="Depth caption")
source(s, "그림: GRID corpus s1 (CC BY 4.0)  ·  EAR: Soukupová & Čech 2016")
notes(s, "EAR은 눈의 세로 길이를 가로 길이로 나눈 값이라, 얼굴이 멀어지거나 가까워져도 거의 그대로입니다. "
         "깜빡임 동안 EAR이 가장 작아진 값을 평소 값으로 나눈 것을 깊이라고 했고, 35% 이상 남으면 끝까지 안 감은 불완전 깜빡임으로 봅니다. "
         "35%는 4명 데이터로 고르고, 다른 3명으로 확인했을 때 일치율 0.985였습니다.")

# --- 7. 어려웠던 점 ① ---
s = S[6]
header(s, "04-1", "어려웠던 점 ① 연속 깜빡임", "다시 뜨다 감는 지점에서 잘라 3번을 3번으로 센다")
p, w, h = pic(s, FIG + "slides/burst_before_after.png", 1.0, 3.2, h=6.6, name="Burst figure")
x = 1.0 + w + 0.5
box(s, x, 3.2, 19.0 - x, 2.9, fill=CARD, name="Problem card")
text(s, x + 0.35, 3.45, 19.0 - x - 0.7, 2.5, [
    ([R("문제", 20, True, LIGHT)], "l", 6),
    ([R("빠르게 3번 깜빡이면 한 번의 긴 감음(0.8초)으로 보여, 길이 제한(0.7초)에 걸려 3번 모두 버려짐", 18, False, SUB)], "l"),
], name="Problem text")
box(s, x, 6.35, 19.0 - x, 3.45, fill=MID, name="Solution card")
text(s, x + 0.35, 6.6, 19.0 - x - 0.7, 3.0, [
    ([R("해결 (v4)", 20, True, LIGHT)], "l", 6),
    ([R("닫힌 상태에서 EAR이 평소의 25% 이상 다시 올랐다가 25% 이상 다시 내려가면 거기서 분리", 18, False, WHITE)], "l", 14),
    ([R("재현율 0.80 → 0.99", 30, True, WHITE)], "l", 2),
    ([R("GRID s1 · 사람 라벨 기준", 15, False, PALE)], "l"),
], name="Solution text")
source(s, "GRID corpus s1 (CC BY 4.0)")
notes(s, "가장 어려웠던 건 연속 깜빡임이었습니다. 빠르게 세 번 깜빡이면 EAR이 기준선 위로 완전히 올라오지 않아서 하나의 긴 감음처럼 보이고, "
         "졸음 같은 긴 감음을 빼려고 둔 0.7초 제한에 걸려 세 번이 다 사라졌습니다. 닫힌 상태에서 다시 뜨다가 감는 반등 지점을 찾아 자르도록 바꿨고, 재현율이 0.80에서 0.99로 올랐습니다.")

# --- 8. 어려웠던 점 ② ---
s = S[7]
header(s, "04-2", "어려웠던 점 ② 사람마다 다른 ‘완전히 감음’", "평소 값으로 나눈 비율로 정규화하고, 기준은 여러 사람 데이터로 정했다")
p, w, h = pic(s, "per_person_crop.png", 5.2, 3.15, h=3.75, name="Per person figure")
cards = [("문제", "같은 ‘완전히 감음’도 사람에 따라 깊이 0.10 ~ 0.33\n안경·눈 모양에 따라 EAR이 덜 내려감", CARD, SUB, LIGHT),
         ("시도", "사람별 자동 기준 (평소 깊이 + 0.15)\n→ 새 사람에서 일치율 0.963으로 오히려 낮음", CARD, SUB, LIGHT),
         ("결정", "평소 EAR로 나눈 비율 + 고정 기준 35%\n4명으로 고르고 3명으로 확인 → 일치율 0.985", MID, WHITE, PALE)]
for k, (a, b, f, tc, hc) in enumerate(cards):
    xx = 1.0 + k * 6.1
    box(s, xx, 7.15, 5.8, 2.75, fill=f, name=f"Card {k+1}")
    text(s, xx + 0.3, 7.3, 5.2, 0.5, [([R(a, 20, True, hc)], "l")], name=f"Card title {k+1}")
    text(s, xx + 0.3, 7.85, 5.2, 1.9, [([R(ln, 16, False, tc)], "l", 2) for ln in b.split("\n")], name=f"Card text {k+1}")
source(s, "GRID corpus s2·s7·s9 (CC BY 4.0)  ·  숫자 = 최소 EAR ÷ 평소 EAR")
notes(s, "두 번째는 사람마다 완전히 감았을 때의 깊이가 다르다는 점이었습니다. 안경을 쓴 사람은 완전히 감아도 0.33까지만 내려가기도 했습니다. "
         "그래서 사람마다 기준을 자동으로 바꾸는 방법도 시도했지만, 새 사람에게 적용하면 오히려 정확도가 떨어졌습니다. "
         "결국 평소 값으로 나눈 비율을 쓰고, 기준은 여러 사람 데이터로 고른 35%로 정했습니다. 실패한 시도도 결과표에 남겨 두었습니다.")

# --- 9. 어려웠던 점 ③ ---
s = S[8]
header(s, "04-3", "어려웠던 점 ③ 실제 사용 환경", "자리를 비우거나 카메라가 느려도 숫자가 틀어지지 않게")
p, w, h = pic(s, FIG + "slides/ui_guide_pause_resume.png", 1.3, 3.15, h=6.75, name="UI guide")
x = 1.3 + w + 0.7
items = [("얼굴 위치 가이드", "타원 안에 얼굴을 맞추면 흰색 → 초록, 1초 유지 후 3초 보정 시작"),
         ("일시정지", "얼굴을 1초 이상 놓치면 멈추고, 멈춘 시간은 분당 횟수 계산에서 뺌"),
         ("처리 속도", "카메라 읽기를 별도 스레드로 → 기다림과 처리를 겹침 (시뮬레이션 약 20 → 30 fps)"),
         ("판정 fps 자동 측정", "카메라가 알려 주는 fps 대신 실제 처리 속도로 깜빡임 길이 계산")]
for k, (a, b) in enumerate(items):
    yy = 3.15 + k * 1.72
    box(s, x, yy, 19.0 - x, 1.5, fill=CARD, name=f"Item {k+1}")
    text(s, x + 0.35, yy + 0.18, 19.0 - x - 0.7, 0.5, [([R(a, 21, True, NAVY)], "l")], name=f"Item title {k+1}")
    text(s, x + 0.35, yy + 0.72, 19.0 - x - 0.7, 0.7, [([R(b, 17, False, SUB)], "l")], name=f"Item text {k+1}")
source(s, "화면: 얼굴을 놓쳐 일시정지된 뒤 다시 맞춘 순간 (Talking Face 영상으로 시뮬레이션)")
notes(s, "세 번째는 실제 사용 환경입니다. 켜자마자 재면 자세를 잡는 동안의 값이 섞여서, 얼굴을 가이드에 맞춘 뒤 보정하고 시작하게 했습니다. "
         "자리를 비우면 일시정지하고 그 시간은 빼서 분당 횟수가 낮게 나오지 않게 했습니다. 또 카메라 읽기와 처리가 순서대로 더해져 느렸던 것을 스레드로 겹쳐서 실시간을 유지했습니다.")

# --- 10. 성능 검증 ---
s = S[9]
header(s, "05", "성능 검증", "처음 보는 공개 데이터 3종에서 깜빡임 검출 F1 0.93 ~ 0.99")
stats = [("0.948", "Talking Face", "영상 1개 · 61회\n잘못 잡음 0"),
         ("0.926", "Eyeblink8", "영상 8개 · 408회\n다른 사람·조명"),
         ("0.993", "GRID 7명", "클립 275개 · 427회\n안경 3명 포함")]
for k, (v, a, b) in enumerate(stats):
    xx = 1.0 + k * 6.1
    box(s, xx, 3.2, 5.8, 3.6, fill=CARD, name=f"Stat card {k+1}")
    text(s, xx, 3.4, 5.8, 1.3, [([R(v, 60, True, NAVY)], "c")], anchor="m", name=f"Stat value {k+1}")
    text(s, xx, 4.75, 5.8, 0.5, [([R(a, 22, True, MID)], "c")], name=f"Stat label {k+1}")
    text(s, xx, 5.35, 5.8, 1.2, [([R(ln, 16, False, SUB)], "c") for ln in b.split("\n")], name=f"Stat desc {k+1}")
rows = [("개선 단계", "무엇을 바꿨나", "결과"),
        ("v2", "다시 뜨는 기준 완화 (0.85 → 0.80), 최대 감음 0.7초", "Eyeblink8 F1 0.852 → 0.910"),
        ("v3", "닫히는 속도 필터 (느린 시선 이동 제외)", "Eyeblink8 잘못 잡음 28 → 12"),
        ("v4", "연속 깜빡임 분할", "GRID 재현율 0.942 → 0.993")]
tb = s.shapes.add_table(4, 3, Inches(1.0), Inches(7.1), Inches(18.0), Inches(2.6))
tb.name = "Version table"
t = tb.table
t.columns[0].width = Inches(2.4); t.columns[1].width = Inches(9.4); t.columns[2].width = Inches(6.2)
for ri, row in enumerate(rows):
    t.rows[ri].height = Inches(0.62)
    for ci, val in enumerate(row):
        cell = t.cell(ri, ci)
        cell.fill.solid(); cell.fill.fore_color.rgb = MID if ri == 0 else WHITE
        cell.text_frame.text = val
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE; cell.margin_left = Inches(0.2)
        r = cell.text_frame.paragraphs[0].runs[0]
        r.font.name = FONT; r.font.size = Pt(21); r.font.bold = ri == 0 or ci != 1
        r.font.color.rgb = WHITE if ri == 0 else (NAVY if ci == 2 else SUB)
set_fonts(tb._element)
source(s, "F1 = 정밀도·재현율의 조화평균  ·  Talking Face (FGNet), Eyeblink8 (Fogelton & Benesova), GRID (Cooke 외 2006, CC BY 4.0)")
notes(s, "검출 정확도는 공개 데이터 세 가지로 확인했습니다. 모두 기준값을 고를 때 쓰지 않은 사람이나 영상입니다. F1 0.93에서 0.99가 나왔고, "
         "아래 표처럼 단계마다 무엇을 바꿨고 수치가 어떻게 변했는지 기록했습니다.\n"
         "[질문 대비] GRID 라벨은 검출기 후보에서 출발해 확인 → 높게 나올 수 있음. 사람이 처음부터 본 s1은 F1 0.979.")

# --- 11. 최신 모델 비교 ---
s = S[10]
header(s, "05", "최신 모델·CNN과 비교", "가벼운 규칙 방식이 깜빡임 전용 딥러닝 모델과 같은 수준")
rows = [("방법", "GRID 7명 F1", "Eyeblink8 F1", "추가 계산 (CPU)"),
        ("EAR 규칙 v4 (우리)", "0.993", "0.926", "거의 0"),
        ("눈 패치 CNN (직접 학습)", "0.963", "학습에 사용", "약 8 ms/프레임"),
        ("BlinkLinMulT densenet121 + 우리 상태 머신", "0.979", "학습에 사용", "약 14 ms/프레임"),
        ("BlinkLinMulT blinkcnn + 우리 상태 머신", "0.974", "0.934", "약 23 ms/프레임")]
tb = s.shapes.add_table(5, 4, Inches(1.0), Inches(3.25), Inches(18.0), Inches(4.4))
tb.name = "SOTA table"
t = tb.table
for ci, wv in enumerate([8.0, 3.2, 3.2, 3.6]):
    t.columns[ci].width = Inches(wv)
for ri, row in enumerate(rows):
    t.rows[ri].height = Inches(0.85)
    for ci, val in enumerate(row):
        cell = t.cell(ri, ci)
        cell.fill.solid(); cell.fill.fore_color.rgb = MID if ri == 0 else (CARD if ri == 1 else WHITE)
        cell.text_frame.text = val
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE; cell.margin_left = Inches(0.25)
        para = cell.text_frame.paragraphs[0]
        if ci > 0:
            para.alignment = PP_ALIGN.CENTER
        r = para.runs[0]
        r.font.name = FONT; r.font.size = Pt(23); r.font.bold = ri <= 1
        r.font.color.rgb = WHITE if ri == 0 else (NAVY if ri == 1 else SUB)
set_fonts(tb._element)
pts = [("모두 처음 보는 GRID에서는 우리 방식이 가장 높음", NAVY),
       ("Eyeblink8에서는 blinkcnn이 약간 높음 (0.934 vs 0.926)", SUB),
       ("딥러닝 모델은 프레임당 14~23 ms 추가 → 30 fps 한계에 가까움", SUB)]
text(s, 1.0, 7.95, 18.0, 1.9, [([R(a, 19, k == 0, c)], "l", 8) for k, (a, c) in enumerate(pts)], name="SOTA points")
source(s, "BlinkLinMulT: Fodor, Fenech, Lőrincz, J. Imaging 2023 (MIT, 공개 가중치로 직접 실행)  ·  자르기·운영점 조건이 원 논문과 다름")
notes(s, "최신 기술과 비교하기 위해 깜빡임 전용 딥러닝 모델인 BlinkLinMulT의 공개 가중치를 같은 데이터에서 직접 돌렸습니다. "
         "모든 모델이 처음 보는 GRID에서는 저희 방식이 가장 높았고, Eyeblink8에서는 blinkcnn이 조금 높았습니다. 딥러닝 모델은 프레임당 14~23ms가 더 들어서, "
         "실시간 웹캠에서는 가벼운 규칙 방식이 유리하다고 판단했습니다. 직접 학습한 CNN은 비교 실험용으로 두었습니다.\n"
         "[질문 대비] 원 논문과 자르기 방식·운영점이 달라 이 모델의 최고 성능이라고 단정하지 않음.")

# --- 12. 시연 + 웹캠 결과 ---
s = S[11]
header(s, "06", "시연", "시작 → 얼굴 가이드 → 감지 → 종료하면 분석 화면")
p, w, h = pic(s, FIG + "slides/ui_example_alert_mesh.png", 1.5, 3.15, h=6.75, name="Live screen")
x = 9.0
box(s, x, 3.15, 10.0, 3.35, fill=CARD, name="Demo card")
text(s, x + 0.45, 3.4, 9.1, 3.0, [
    ([R("시연 순서", 20, True, LIGHT)], "l", 8),
    ([R("1  감지 시작 → 얼굴 가이드 맞추기 (흰색 → 초록)", 20, False, NAVY)], "l", 4),
    ([R("2  보통 깜빡임 · 반만 감기 → 그래프의 빨강/주황 점", 20, False, NAVY)], "l", 4),
    ([R("3  자리 비우기 → 일시정지, 돌아오면 이어서", 20, False, NAVY)], "l", 4),
    ([R("4  감지 종료 → 분석 화면 (png · csv 저장)", 20, False, NAVY)], "l"),
], name="Demo steps")
box(s, x, 6.75, 10.0, 3.15, fill=WHITE, line=ORANGE, name="Webcam result card")
text(s, x + 0.45, 6.95, 9.1, 2.8, [
    ([R("내 웹캠 1분 측정 (녹화 후 채울 칸)", 20, True, ORANGE)], "l", 8),
    ([R("직접 센 깜빡임 __회  /  프로그램 __회", 20, False, NAVY)], "l", 4),
    ([R("반만 감기 __회 중 불완전 판정 __회", 20, False, NAVY)], "l", 4),
    ([R("처리 속도 __ fps (노트북 웹캠)", 20, False, NAVY)], "l"),
], name="Webcam result")
notes(s, "(실시간 시연) 시작 버튼을 누르면 얼굴 가이드가 나오고, 맞추면 초록색으로 바뀐 뒤 3초 보정하고 감지를 시작합니다. 보통 깜빡임과 반만 감는 깜빡임을 해 보고, "
         "자리를 비우면 일시정지되는 것, 종료하면 분석 화면이 나오는 것까지 보여 드리겠습니다.\n"
         "[준비] 시연이 실패할 때를 대비해 녹화 영상을 같이 준비. 오른쪽 아래 칸은 웹캠 1분 측정 후 숫자를 채울 것.")

# --- 13. 한계와 향후 과제 ---
s = S[12]
header(s, "06", "한계와 향후 과제", "측정 도구로서의 범위를 분명히 하고, 남은 검증을 정리")
cards = [("진단 도구가 아님", "불완전 깜빡임과 증상의 관계는 연구마다 다름\n→ 패턴을 보여 주고 휴식을 권하는 용도",
          "증상 설문과 함께 장기간 측정"),
         ("기준이 논문과 다름", "논문: 영상 판독·적외선·간섭계\n우리: EAR 깊이 35% → 숫자 1:1 비교 불가",
          "전용 장비 측정값과 같은 영상으로 비교"),
         ("데이터 규모", "불완전 라벨 34회 · 검증 3명\n짧은 깜빡임은 30fps에서 3~12프레임",
          "더 많은 사람 · 60fps 카메라로 재검증")]
for k, (a, b, c) in enumerate(cards):
    xx = 1.0 + k * 6.1
    box(s, xx, 3.2, 5.8, 6.55, fill=CARD, name=f"Limit card {k+1}")
    text(s, xx + 0.35, 3.5, 5.1, 0.6, [([R(a, 23, True, NAVY)], "l")], name=f"Limit title {k+1}")
    text(s, xx + 0.35, 4.3, 5.1, 2.6, [([R(ln, 19, False, SUB)], "l", 8) for ln in b.split("\n")], name=f"Limit text {k+1}")
    box(s, xx + 0.35, 7.7, 5.1, 1.7, fill=WHITE, name=f"Next box {k+1}")
    text(s, xx + 0.6, 7.85, 4.6, 1.4, [([R("향후", 17, True, LIGHT)], "l", 4), ([R(c, 19, True, MID)], "l")],
         name=f"Next text {k+1}")
notes(s, "한계도 정리했습니다. 이 프로그램은 진단 도구가 아니고, 논문들과 판정 기준이 달라 숫자를 직접 비교할 수 없습니다. 또 불완전 깜빡임 정답 데이터가 적습니다. "
         "앞으로 증상 설문과 함께 장기간 측정하고, 더 많은 사람과 높은 fps 카메라로 다시 검증해 보고 싶습니다.")

# ===================== 14. 감사합니다 =====================
s = S[13]
for sh in s.shapes:
    if not sh.has_text_frame:
        continue
    t = sh.text_frame.text
    if "REALLYGREAT" in t:
        footer(sh)
    elif t.startswith("이메일"):
        paras = sh.text_frame.paragraphs
        for para, new in zip(paras, ["이름 :", "소속 :", "코드 :", "자료 :"]):
            para.runs[0].text = new
    elif t.startswith("hello@"):
        paras = sh.text_frame.paragraphs
        for para, new in zip(paras, ["한건희", "군산대 컴퓨터정보공학과", "github.com/hgh1122/blink_project", "docs/results.md · devlog.md"]):
            para.runs[0].text = new
            for r in para.runs[1:]:
                r._r.getparent().remove(r._r)
        sh.width = Inches(4.2)
    set_fonts(sh._element)
for sh in s.shapes:
    if sh.has_text_frame and sh.text_frame.text == "Contact Information":
        sh.text_frame.paragraphs[0].runs[0].text = "Project"
for sh in s.shapes:
    if sh.left > Inches(14) and sh.top > Inches(7):
        sh.left = sh.left - Inches(1.6)
notes(s, "들어 주셔서 감사합니다. 질문 받겠습니다.")

# ===================== 15. 참고문헌 (백업) =====================
s = S[14]
header(s, "+", "참고문헌 · 데이터 출처", None)
refs = [
    ("배경", "Chu, C. A., Rosenfield, M., Portello, J. K. Blink patterns: reading from a computer screen versus hard copy. Optom Vis Sci 91(3), 2014."),
    ("", "Portello, J. K., Rosenfield, M., Chu, C. A. Blink rate, incomplete blinks and computer vision syndrome. Optom Vis Sci 90(5), 2013."),
    ("", "Argilés, M. 외. Blink rate and incomplete blinks in six different controlled hard-copy and electronic reading conditions. IOVS 56(11), 2015."),
    ("", "Jie, Y. 외. Evaluation of incomplete blinking as a measurement of dry eye disease. Ocul Surf, 2019."),
    ("비교", "Real-Time Blink Detection as an Indicator of Computer Vision Syndrome in Real-Life Settings. IJERPH 20(5), 2023."),
    ("", "Fodor, Á., Fenech, K., Lőrincz, A. BlinkLinMulT: Transformer-based eye blink detection. J. Imaging 9(10), 2023."),
    ("방법", "Soukupová, T., Čech, J. Real-time eye blink detection using facial landmarks. CVWW 2016  ·  Google MediaPipe Face Landmarker (Apache 2.0)."),
    ("데이터", "Talking Face Video (FGNet)  ·  Eyeblink8 (Fogelton & Benesova, GPL3)  ·  GRID corpus (Cooke 외 2006, Zenodo 3625687, CC BY 4.0)."),
]
paras = []
for tag, ref in refs:
    paras.append(([R((tag + "   ") if tag else "", 15, True, LIGHT), R(ref, 15, False, SUB)], "l", 12))
box(s, 1.0, 2.2, 18.0, 6.9, fill=CARD, name="Ref card")
text(s, 1.4, 2.55, 17.2, 7.1, paras, name="References")
notes(s, "백업 슬라이드: 질문이 나오면 보여 줄 참고문헌과 데이터 출처.")

for sl in S:
    set_fonts(sl.shapes._spTree)
prs.save("blink_monitor_presentation.pptx")
print("saved")
