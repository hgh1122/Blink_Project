"""2·4·5·10·11·13번 슬라이드 구성 다시 만들기 (제목·글머리 자리표시자는 그대로, 나머지 도형만 새로)"""
import copy
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from PIL import Image
from pptx.oxml.ns import qn

FIG = "/home/claude/v4/repo/docs/figures/slides_ko/"
C = lambda h: RGBColor.from_string(h)
ORANGE, BLUE, PURPLE, TEAL = "E8A33D", "4FA3E0", "C77DDB", "3FA796"
TITLE_OR, DARK, GRAY, LGRAY, CARD, LINE = "F39200", "262626", "707070", "A6A6A6", "F5F5F5", "DDDDDD"
BADGE = [ORANGE, BLUE, PURPLE, TEAL]

prs = Presentation("blink_monitor_presentation.pptx")
S = prs.slides


def clear(slide):
    for sh in list(slide.shapes):
        if not sh.is_placeholder:
            sh._element.getparent().remove(sh._element)


def shape(slide, kind, x, y, w, h, fill=None, line=None, lw=1.0, name=None):
    s = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        s.fill.solid(); s.fill.fore_color.rgb = C(fill)
    else:
        s.fill.background()
    if line:
        s.line.color.rgb = C(line); s.line.width = Pt(lw)
    else:
        s.line.fill.background()
    st = s._element.find(qn("p:style"))             # 테마 기본 효과(그림자) 제거 → 평평한 카드
    if st is not None:
        st.getparent().remove(st)
    if name:
        s.name = name
    return s


def text(slide, x, y, w, h, paras, anchor="t", name=None):
    """paras: [ [ (글자, 크기, 굵게, 색), ... ], ... ]  (문단마다 run 목록) 또는 (runs, 정렬, 문단뒤간격)"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE}[anchor]
    for i, item in enumerate(paras):
        runs, align, after = item if isinstance(item, tuple) else (item, "l", 0)
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
        if after:
            p.space_after = Pt(after)
        for t, size, bold, color in runs:
            r = p.add_run(); r.text = t
            r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = C(color)
    return tb


def badge(slide, x, y, n, name=None):
    b = shape(slide, MSO_SHAPE.OVAL, x, y, 0.24, 0.24, fill=BADGE[n - 1], line="FFFFFF", lw=0.75,
              name=name or f"badge-{n}")
    tf = b.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = str(n)
    r.font.size = Pt(10); r.font.bold = True; r.font.color.rgb = C("FFFFFF")
    return b


def card(slide, x, y, w, h, bar=None, fill=CARD, name="card"):
    shape(slide, MSO_SHAPE.RECTANGLE, x, y, w, h, fill=fill, name=name)
    if bar:
        shape(slide, MSO_SHAPE.RECTANGLE, x, y, 0.06, h, fill=bar, name=name + "-bar")


def line(slide, x1, y1, x2, y2, color=LINE, w=1.0, name="line"):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = C(color); c.line.width = Pt(w); c.name = name
    return c


def arrow(slide, x, y, w=0.22, h=0.26, color=LGRAY, name="arrow"):
    return shape(slide, MSO_SHAPE.CHEVRON, x, y, w, h, fill=color, name=name)


def source(slide, t, y=6.5):
    text(slide, 0.35, y, 9.3, 0.22, [([(t, 8, False, GRAY)], "r", 0)], name="source")


def pic(slide, path, x, y, w=None, h=None, name="figure"):
    im = Image.open(path)
    if w and not h:
        h = w * im.height / im.width
    if h and not w:
        w = h * im.width / im.height
    p = slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
    p.name = name
    return p, w, h


def style_chart(ch, title=None):
    ch.font.size = Pt(10)
    ch.font.color.rgb = C(GRAY)
    if title:
        ch.has_title = True
        ch.chart_title.text_frame.text = title
        r = ch.chart_title.text_frame.paragraphs[0].runs[0]
        r.font.size = Pt(12); r.font.bold = True; r.font.color.rgb = C(DARK)
    else:
        ch.has_title = False


# ======================= 2. Outline: 이야기 흐름 로드맵 =======================
s = S[1]
clear(s)
secs = [("문제 제기", "화면에서 늘어나는\n불완전 깜빡임"),
        ("목표와 차별점", "횟수 + 불완전 비율을\n웹캠으로"),
        ("구조와 알고리즘", "랜드마크 → EAR\n→ 상태 머신"),
        ("어려웠던 점", "연속 깜빡임 · 사람별 차이\n· 실제 사용 환경"),
        ("성능 검증", "공개 데이터 3종\n최신 모델과 비교"),
        ("시연과 한계", "실시간 시연\n남은 검증")]
groups = [("왜", 0, 1, LGRAY), ("어떻게", 2, 3, ORANGE), ("얼마나 잘", 4, 5, BLUE)]
xs = [0.95 + k * 1.62 for k in range(6)]              # 각 단계 원의 중심 x
ly = 3.55                                              # 가로선 y
for g, a, b, col in groups:
    gx, gw = xs[a] - 0.72, xs[b] - xs[a] + 1.44
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, gx, 2.45, gw, 0.42, fill=CARD, name=f"group-{g}")
    text(s, gx, 2.45, gw, 0.42, [([(g, 13, True, col if col != LGRAY else GRAY)], "c", 0)], anchor="m",
         name=f"group-text-{g}")
line(s, xs[0], ly, xs[-1], ly, color=LINE, w=2.0, name="roadmap-line")
for k, (t, d) in enumerate(secs):
    core = k in (2, 3)
    col = ORANGE if core else (BLUE if k >= 4 else LGRAY)
    shape(s, MSO_SHAPE.OVAL, xs[k] - 0.3, ly - 0.3, 0.6, 0.6, fill=col, line="FFFFFF", lw=2, name=f"node-{k+1}")
    text(s, xs[k] - 0.3, ly - 0.3, 0.6, 0.6, [([(f"{k+1:02d}", 14, True, "FFFFFF")], "c", 0)], anchor="m",
         name=f"node-num-{k+1}")
    text(s, xs[k] - 0.78, 4.05, 1.56, 0.35, [([(t, 13, True, DARK)], "c", 0)], name=f"sec-title-{k+1}")
    text(s, xs[k] - 0.78, 4.45, 1.56, 0.8, [([(ln, 10, False, GRAY)], "c", 2) for ln in d.split("\n")],
         name=f"sec-desc-{k+1}")
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, xs[2] - 0.95, 5.45, xs[3] - xs[2] + 1.9, 0.55, fill="FDF3E4",
      name="core-note")
text(s, xs[2] - 0.95, 5.45, xs[3] - xs[2] + 1.9, 0.55,
     [([("발표의 중심: 판정 방법과 막혔던 문제의 해결", 11, True, "B36B00")], "c", 0)], anchor="m",
     name="core-note-text")

# ======================= 4. Goal & Contribution: 기존 → 우리 기여 4가지 =======================
s = S[3]
clear(s)
card(s, 0.4, 2.35, 2.75, 3.75, fill=CARD, name="before")
text(s, 0.6, 2.5, 2.4, 0.3, [([("기존 웹캠 깜빡임 측정", 13, True, GRAY)], "l", 0)], name="before-title")
line(s, 0.6, 2.88, 2.95, 2.88, color=LINE, w=1.0)
olds = ["분당 횟수만 센다", "눈이 완전히 감겨야\n깜빡임 1회", "사람마다 다른 눈 크기는\n다루지 않음", "검출 정확도 보고 없음"]
y = 3.05
for t in olds:
    n = t.count("\n") + 1
    text(s, 0.6, y, 2.4, 0.3 * n, [([(ln, 11, False, GRAY)], "l", 0) for ln in t.split("\n")], name="before-item")
    y += 0.3 * n + 0.22
text(s, 0.6, 5.7, 2.4, 0.3, [([("예: IJERPH 2023 실생활 웹캠 측정", 8, False, LGRAY)], "l", 0)], name="before-src")
arrow(s, 3.3, 4.0, 0.3, 0.42, color=ORANGE, name="before-after-arrow")
items = [("불완전 깜빡임까지 구분", "감긴 깊이 = 최소 EAR ÷ 평소 EAR,  35% 이상 남으면 불완전"),
         ("사람별 보정", "시작 직후 3초 동안 평소 눈 크기를 재서 나눔 → 눈 크기·거리와 무관"),
         ("공개 데이터로 정확도 검증", "3종 데이터에서 정밀도·재현율, F1 0.93 ~ 0.99"),
         ("실제로 쓰는 흐름", "얼굴 가이드 → 보정 → 감지 ↔ 일시정지 → 분석 화면")]
for k, (t, d) in enumerate(items):
    yy = 2.35 + k * 0.95
    card(s, 3.85, yy, 5.75, 0.82, bar=BADGE[k], name=f"contrib-{k+1}")
    badge(s, 3.73, yy - 0.1, k + 1)
    text(s, 4.1, yy + 0.1, 5.35, 0.3, [([(t, 13, True, DARK)], "l", 0)], name=f"contrib-title-{k+1}")
    text(s, 4.1, yy + 0.45, 5.35, 0.3, [([(d, 10.5, False, GRAY)], "l", 0)], name=f"contrib-desc-{k+1}")
text(s, 3.85, 6.2, 5.75, 0.3, [([("진단 도구가 아니라, ", 10.5, False, GRAY), ("측정해서 보여 주고 휴식을 권하는 도구", 10.5, True, "B36B00")], "l", 0)],
     name="not-diagnosis")

# ======================= 5. System Architecture: 단계별 실제 화면 =======================
s = S[4]
clear(s)
stages = [("웹캠 입력", "arch1_input.png", "640×480, 거울 반전\n읽기는 별도 스레드"),
          ("얼굴 랜드마크", "arch2_landmarks.png", "MediaPipe 478점\n눈 주변 12점 사용"),
          ("눈 개방도 EAR", "arch3_ear.png", "세로 2개(파랑) ÷\n가로 1개(주황)"),
          ("깜빡임 상태 머신", "arch4_state.png", "열림 → 닫힘 → 열림\n최소값 = 감긴 깊이"),
          ("통계 · 알림", "arch5_stats.png", "분당 횟수 · 불완전 %\n휴식 알림 · 분석 화면")]
TW, GAP, X0, IY, IH = 1.66, 0.19, 0.4, 2.62, 1.277
for k, (t, f, d) in enumerate(stages):
    x = X0 + k * (TW + GAP)
    col = ORANGE if k == 3 else DARK
    text(s, x, 2.28, TW, 0.28, [([(f"{k+1}  ", 12, True, TITLE_OR), (t, 12, True, col)], "c", 0)], name=f"stage-title-{k+1}")
    im = Image.open(FIG + f)
    ih = TW * im.height / im.width
    shape(s, MSO_SHAPE.RECTANGLE, x, IY, TW, IH, fill="1E1E1E" if k == 4 else CARD, name=f"stage-bg-{k+1}")
    pic(s, FIG + f, x, IY + (IH - ih) / 2, w=TW, name=f"stage-img-{k+1}")
    if k == 3:
        shape(s, MSO_SHAPE.RECTANGLE, x, IY, TW, IH, line=ORANGE, lw=2.0, name="stage-highlight")
    text(s, x, IY + IH + 0.1, TW, 0.5, [([(ln, 9.5, False, GRAY)], "c", 1) for ln in d.split("\n")], name=f"stage-desc-{k+1}")
    if k < 4:
        arrow(s, x + TW + 0.03, IY + IH / 2 - 0.1, 0.13, 0.2, name=f"stage-arrow-{k+1}")
text(s, X0, 4.62, 9.2, 0.25, [([("처리 시간: 노트북 CPU에서 1프레임 약 7 ms  (얼굴 찾기 4.5 + 그리기 2.4 + 읽기 0.5)", 9.5, True, DARK)], "r", 0)],
     name="timing")
line(s, X0, 4.98, 9.6, 4.98, color=LINE)
text(s, X0, 5.08, 4, 0.28, [([("수업 내용과의 연결", 12, True, BLUE)], "l", 0)], name="course-label")
course = [("10장 동적 비전", "얼굴 그물망을 그리는 실습에서 → 그 점으로 '깜빡임 판정'까지", 2, BLUE),
          ("8장 CNN", "눈 열림/닫힘 CNN 직접 학습 → 규칙 방식과 비교 실험", 3, PURPLE),
          ("6장 비전 에이전트", "상태 머신으로 깜빡임 · 화면 흐름(대기→감지→일시정지) 판정", 4, ORANGE)]
for k, (t, d, stg, col) in enumerate(course):
    x = X0 + k * 3.1
    card(s, x, 5.45, 2.95, 0.95, bar=col, name=f"course-{k+1}")
    text(s, x + 0.18, 5.53, 2.7, 0.28, [([(t, 11.5, True, DARK), (f"   → {stg}단계", 9, False, col)], "l", 0)],
         name=f"course-title-{k+1}")
    text(s, x + 0.18, 5.85, 2.7, 0.5, [([(d, 9.5, False, GRAY)], "l", 0)], name=f"course-desc-{k+1}")

# ======================= 10. Evaluation: 버전별 F1 막대 + 개선 카드 =======================
s = S[9]
clear(s)
cd = CategoryChartData()
cd.categories = ["Talking Face", "Eyeblink8", "GRID 7명"]
cd.add_series("v2", (0.948, 0.910, 0.965))
cd.add_series("v3  + 닫힘 속도 필터", (0.948, 0.926, 0.968))
cd.add_series("v4  + 연속 깜빡임 분할", (0.948, 0.926, 0.993))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.3), Inches(2.25), Inches(5.6), Inches(3.55), cd)
gf.name = "chart-f1-by-version"
ch = gf.chart
style_chart(ch, "깜빡임 검출 F1 (버전별)")
ch.has_legend = True
ch.legend.position = XL_LEGEND_POSITION.BOTTOM
ch.legend.include_in_layout = False
ch.legend.font.size = Pt(9)
plot = ch.plots[0]
plot.gap_width = 60
plot.overlap = -10
for ser, col in zip(plot.series, [LGRAY, BLUE, ORANGE]):
    ser.format.fill.solid(); ser.format.fill.fore_color.rgb = C(col)
plot.has_data_labels = True
dl = plot.data_labels
dl.number_format = "0.000"; dl.number_format_is_linked = False
dl.position = XL_LABEL_POSITION.OUTSIDE_END
dl.font.size = Pt(8); dl.font.color.rgb = C(GRAY)
va = ch.value_axis
va.minimum_scale = 0.85; va.maximum_scale = 1.0; va.major_unit = 0.05
va.has_major_gridlines = True
va.major_gridlines.format.line.color.rgb = C("EEEEEE")
va.tick_labels.number_format = "0.00"; va.tick_labels.number_format_is_linked = False
va.format.line.fill.background()
va.tick_labels.font.size = Pt(9)
ca = ch.category_axis
ca.tick_labels.font.size = Pt(10); ca.tick_labels.font.bold = True
ca.format.line.color.rgb = C(LINE)
sets = ["영상 1개 · 61회", "영상 8개 · 408회", "클립 275개 · 427회"]
text(s, 0.3, 5.85, 5.6, 0.25, [([("   ·   ".join(sets), 8.5, False, GRAY)], "c", 0)], name="dataset-sizes")
imps = [("v2  기준 완화", "다시 뜨는 기준 0.85 → 0.80, 최대 감음 0.7초", "Eyeblink8 F1", "0.852 → 0.910"),
        ("v3  닫힘 속도 필터", "천천히 내려가는 시선 이동은 깜빡임에서 제외", "Eyeblink8 잘못 잡음", "28 → 12"),
        ("v4  연속 깜빡임 분할", "닫힌 채 다시 뜨다 감으면 그 지점에서 나눔", "GRID 재현율", "0.942 → 0.993")]
for k, (t, d, m, v) in enumerate(imps):
    yy = 2.3 + k * 1.22
    card(s, 6.15, yy, 3.45, 1.08, bar=[LGRAY, BLUE, ORANGE][k], name=f"improve-{k+1}")
    text(s, 6.35, yy + 0.08, 3.15, 0.27, [([(t, 12, True, DARK)], "l", 0)], name=f"improve-title-{k+1}")
    text(s, 6.35, yy + 0.38, 3.15, 0.25, [([(d, 9, False, GRAY)], "l", 0)], name=f"improve-desc-{k+1}")
    text(s, 6.35, yy + 0.68, 3.15, 0.32, [([(m + "  ", 9.5, False, GRAY), (v, 15, True, TITLE_OR)], "l", 0)],
         name=f"improve-metric-{k+1}")
source(s, "모두 기준값을 고를 때 쓰지 않은 사람·영상  ·  Talking Face (FGNet), Eyeblink8 (Fogelton & Benesova), GRID (Cooke 외 2006, CC BY 4.0)", y=6.22)

# ======================= 11. Comparison: 정확도 막대 + 계산 시간 막대 =======================
s = S[10]
clear(s)
methods = ["BlinkLinMulT blinkcnn*", "BlinkLinMulT densenet121*", "눈 패치 CNN (직접 학습)", "EAR 규칙 v4 (우리)"]
f1 = (0.974, 0.979, 0.963, 0.993)
ms = (23, 14, 8, 0.3)


def hbar(x, w, title, vals, fmt, vmin, vmax, show_cats, name):
    cd = CategoryChartData()
    cd.categories = methods
    cd.add_series(title, vals)
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(x), Inches(2.25), Inches(w), Inches(2.75), cd)
    gf.name = name
    ch = gf.chart
    style_chart(ch, title)
    ch.has_legend = False
    pl = ch.plots[0]
    pl.gap_width = 45
    ser = pl.series[0]
    for i in range(4):
        pt = ser.points[i]
        pt.format.fill.solid(); pt.format.fill.fore_color.rgb = C(ORANGE if i == 3 else LGRAY)
    pl.has_data_labels = True
    pl.data_labels.number_format = fmt; pl.data_labels.number_format_is_linked = False
    pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    pl.data_labels.font.size = Pt(10); pl.data_labels.font.bold = True; pl.data_labels.font.color.rgb = C(DARK)
    va = ch.value_axis
    va.minimum_scale = vmin; va.maximum_scale = vmax
    va.has_major_gridlines = False
    va.visible = False
    ca = ch.category_axis
    ca.format.line.color.rgb = C(LINE)
    ca.tick_labels.font.size = Pt(10)
    if not show_cats:
        ca.tick_labels.font.size = Pt(1)
        ca.tick_labels.font.color.rgb = C("FFFFFF")
    return ch


hbar(0.3, 5.6, "정확도: GRID 7명 F1 (모두 처음 보는 데이터)", f1, "0.000", 0.90, 1.0, True, "chart-accuracy")
hbar(6.05, 3.6, "추가 계산 (ms/프레임, CPU)", ms, '[<1]"≈ 0";0', 0, 28, False, "chart-cost")
notes2 = [("정확도", "처음 보는 GRID에서는 우리 방식이 가장 높고, Eyeblink8에서는 blinkcnn이 조금 높음 (0.934 vs 0.926)"),
          ("속도", "딥러닝은 프레임당 14~23 ms 추가 → 30 fps 한 프레임 예산(33 ms)의 절반 이상"),
          ("결론", "실시간 웹캠에는 가벼운 규칙 방식, CNN은 비교 실험·보조 신호로")]
for k, (t, d) in enumerate(notes2):
    yy = 5.15 + k * 0.42
    badge(s, 0.4, yy + 0.04, k + 1)
    text(s, 0.75, yy + 0.04, 8.9, 0.3, [([(t + "   ", 11, True, DARK), (d, 10.5, False, GRAY)], "l", 0)], name=f"cmp-note-{k+1}")
source(s, "* BlinkLinMulT (Fodor 외, J. Imaging 2023, MIT) 공개 가중치에 우리 상태 머신을 붙여 실행 · 자르기·운영점 조건이 원 논문과 다름", y=6.45)

# ======================= 13. Limitations: 한계 → 향후 =======================
s = S[12]
clear(s)
rows = [("진단 도구가 아님", "불완전 깜빡임과 증상의 관계는 연구마다 다름", "증상 설문과 함께 장기간 측정"),
        ("판정 기준이 논문과 다름", "논문: 영상 판독·적외선·간섭계  /  우리: EAR 깊이 35%", "전용 장비 측정값과 같은 영상으로 비교"),
        ("데이터가 적음", "불완전 라벨 34회 · 확인 3명, 30fps에서 짧은 깜빡임은 3~12프레임", "더 많은 사람 · 60fps 카메라로 재검증")]
text(s, 0.4, 2.3, 5.4, 0.28, [([("한계", 12, True, GRAY)], "l", 0)], name="col-limit")
text(s, 6.4, 2.3, 3.2, 0.28, [([("향후 과제", 12, True, TEAL)], "l", 0)], name="col-next")
for k, (t, d, n) in enumerate(rows):
    yy = 2.7 + k * 1.2
    card(s, 0.4, yy, 5.45, 1.0, bar=BADGE[k], name=f"limit-{k+1}")
    badge(s, 0.28, yy - 0.1, k + 1)
    text(s, 0.62, yy + 0.14, 5.1, 0.3, [([(t, 13, True, DARK)], "l", 0)], name=f"limit-title-{k+1}")
    text(s, 0.62, yy + 0.52, 5.1, 0.4, [([(d, 10.5, False, GRAY)], "l", 0)], name=f"limit-desc-{k+1}")
    arrow(s, 5.98, yy + 0.36, 0.25, 0.3, color=LGRAY, name=f"limit-arrow-{k+1}")
    shape(s, MSO_SHAPE.RECTANGLE, 6.4, yy, 3.2, 1.0, fill="FFFFFF", line=TEAL, lw=1.25, name=f"next-{k+1}")
    text(s, 6.58, yy, 2.9, 1.0, [([(n, 11.5, True, DARK)], "l", 0)], anchor="m", name=f"next-text-{k+1}")

prs.save("blink_monitor_presentation_v2.pptx")
print("saved")
