"""연구실 템플릿(PRISM·KSNU 로고, 주황) → 처음 템플릿(파랑 미니멀, 16:9, Noto Sans KR) 스타일로 변환"""
import re, shutil, zipfile, os
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

SRC, OUT = "blink_monitor_presentation_v2.pptx", "blink_monitor_presentation_v3.pptx"
IN = 914400
K = 13.333 / 10.0                                     # 4:3 → 16:9 가로 비율
FONT = "Noto Sans KR"

# 처음 템플릿 색 (남색·회청·하늘색 단색 계열)
COLOR_MAP = {
    "F39200": "152437",   # 제목 주황 → 남색
    "E8A33D": "2E5C99",   # 강조·마커1 → 진한 파랑
    "B36B00": "2E5C99",
    "4FA3E0": "6E93C6",   # 마커2 → 중간 파랑
    "5F8FCF": "6E93C6",
    "C77DDB": "8FADD1",   # 마커3 → 하늘색
    "7F78D6": "8FADD1",
    "3FA796": "36475D",   # 마커4 → 회청
    "44A436": "36475D",
    "00B0F0": "36475D",   # 1단 글머리 청록 → 회청
    "00AEEF": "36475D",
    "FDF3E4": "E7F2FF",   # 연주황 배경 → 연하늘
    "F5F5F5": "F2F6FB",   # 카드 회색 → 아주 연한 하늘
    "262626": "152437",   # 본문 검정 → 남색
    "707070": "506074",   # 회색 글 → 템플릿 회청 글
}

prs = Presentation(SRC)
OW = prs.slide_width
prs.slide_width = Inches(13.333)


def box(sh):
    return sh.left, sh.top, sh.width, sh.height


def contains(pb, sb, pad=Inches(0.13)):
    x, y, w, h = pb
    cx, cy = sb[0] + sb[2] / 2, sb[1] + sb[3] / 2
    return x - pad <= cx <= x + w + pad and y - pad <= cy <= y + h + pad


def transform(shapes):
    """그림은 크기 유지·중심만 이동, 그림에 붙은 마커도 같은 만큼 이동, 나머지는 가로로 늘림"""
    orig = {sh.shape_id: box(sh) for sh in shapes if sh.left is not None}   # 옮기기 전 위치로 판단
    pics = [sh for sh in shapes if sh.shape_type == 13]
    moves = {p.shape_id: int((p.left + p.width / 2) * (K - 1)) for p in pics}
    for sh in shapes:
        if sh.left is None:
            continue
        l, t, w, h = orig[sh.shape_id]
        sh.left, sh.top, sh.width, sh.height = l, t, w, h   # 물려받은 위치도 명시 (left 만 쓰면 top 이 0 이 됨)
        if sh.shape_id in moves:
            sh.left = sh.left + moves[sh.shape_id]
            continue
        host = None
        big_text = sh.has_text_frame and sh.shape_type == 17 and sh.width > Inches(2.0)
        if not big_text:
            for p in pics:
                if contains(orig[p.shape_id], orig[sh.shape_id]) and sh.width <= p.width + Inches(0.1):
                    host = p
                    break
        if host is not None:
            sh.left = orig[sh.shape_id][0] + moves[host.shape_id]
        elif sh.width < Inches(0.4):                   # 작은 도형(번호, 화살표): 크기 유지, 중심만
            cx = sh.left + sh.width / 2
            sh.left = int(cx * K - sh.width / 2)
        else:
            sh.left = int(sh.left * K)
            sh.width = int(sh.width * K)


# ---------- 1. 슬라이드 도형 16:9 로 ----------
for s in prs.slides:
    transform(list(s.shapes))
for lay in prs.slide_layouts:
    for sh in lay.placeholders:
        if sh.left is not None:
            l, t, w, h = sh.left, sh.top, sh.width, sh.height
            sh.left, sh.top, sh.width, sh.height = int(l * K), t, int(w * K), h

# ---------- 2. 마스터: 로고 지우고 템플릿의 위·아래 띠 ----------
m = prs.slide_master
for sh in list(m.shapes):
    if sh.shape_type == 13 or (sh.shape_type == 1 and sh.top < Inches(0.2)):
        sh._element.getparent().remove(sh._element)
    elif sh.is_placeholder:
        l, t, w, h = sh.left, sh.top, sh.width, sh.height
        sh.left, sh.top, sh.width, sh.height = int(l * K), t, int(w * K), h
    elif sh.name.startswith("Slide Number"):
        sh.left = Inches(13.333 - 0.75)
        sh.top = Inches(7.0)


TMP = prs.slides[0]


def bar(y, h, col, name):
    r = TMP.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(y), prs.slide_width, Inches(h))   # 마스터엔 add_shape 가 없어서 슬라이드에서 만들어 옮김
    r.fill.solid(); r.fill.fore_color.rgb = RGBColor.from_string(col)
    r.line.fill.background()
    st = r._element.find(qn("p:style"))
    if st is not None:
        st.getparent().remove(st)
    r.name = name
    sp = r._element
    sp.getparent().remove(sp)
    m.shapes._spTree.insert(2, sp)                      # 맨 뒤(배경 쪽)로


bar(0.0, 0.07, "354457", "top-bar")
bar(0.07, 0.035, "8FADD1", "top-stripe")
bar(7.5 - 0.105, 0.035, "8FADD1", "bottom-stripe")
bar(7.5 - 0.07, 0.07, "354457", "bottom-bar")
ft = TMP.shapes.add_textbox(Inches(0.33), Inches(7.08), Inches(6), Inches(0.25))
ft.name = "footer-text"
tf = ft.text_frame
tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
r = tf.paragraphs[0].add_run()
r.text = "COMPUTER VISION TERM PROJECT  ·  EYE BLINK MONITOR"
r.font.size = Pt(8); r.font.bold = True; r.font.color.rgb = RGBColor.from_string("36475D")
el = ft._element
el.getparent().remove(el)
m.shapes._spTree.append(el)

# ---------- 표지: 처음 템플릿 표지 구성 (띠 라벨 · 하늘색 한 줄 · 남색 큰 제목) ----------
cov = prs.slides[0]
for sh in list(cov.shapes):
    if sh.is_placeholder:
        sh._element.getparent().remove(sh._element)
W = 13.333


def ctext(sl, y, h, t, size, bold, col, x=0.0, w=W, align=PP_ALIGN.CENTER, name="cover-text"):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.name = name
    tf = tb.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = t
    r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = RGBColor.from_string(col)
    return tb


band = cov.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(W / 2 - 3.0), Inches(2.0), Inches(6.0), Inches(0.5))
band.fill.solid(); band.fill.fore_color.rgb = RGBColor.from_string("C9DBF0"); band.line.fill.background()
st = band._element.find(qn("p:style"))
if st is not None:
    st.getparent().remove(st)
band.name = "cover-band"
ctext(cov, 2.0, 0.5, "컴퓨터 비전 기말 대체 텀프로젝트", 16, True, "36475D", name="cover-label")
ctext(cov, 2.75, 0.9, "화면 사용 중", 44, True, "8FADD1", name="cover-line1")
ctext(cov, 3.6, 1.15, "눈 깜빡임 모니터", 60, True, "152437", name="cover-title")
ctext(cov, 4.85, 0.5, "웹캠으로 재는 분당 깜빡임 횟수와 불완전 깜빡임 비율", 18, False, "506074", name="cover-sub")
ctext(cov, 6.55, 0.35, "발표자 : 한건희  (컴퓨터정보공학과)", 13, True, "36475D", x=W - 6.33, w=6.0,
      align=PP_ALIGN.RIGHT, name="cover-presenter")

prs.save("_tmp.pptx")

# ---------- 3. XML: 색 바꾸기, 글꼴 바꾸기 ----------
shutil.rmtree("_un", ignore_errors=True)
zipfile.ZipFile("_tmp.pptx").extractall("_un")
for path in Path("_un/ppt").rglob("*.xml"):
    s = path.read_text(encoding="utf8")
    t = s
    for a, b in COLOR_MAP.items():
        t = re.sub(f'srgbClr val="{a}"', f'srgbClr val="{b}"', t, flags=re.I)
    if "theme" in path.parts[-2] or path.name.startswith("theme"):
        t = re.sub(r'<a:latin typeface="[^"]*"', f'<a:latin typeface="{FONT}"', t)
        t = re.sub(r'<a:ea typeface="[^"]*"', f'<a:ea typeface="{FONT}"', t)
        t = re.sub(r'<a:font script="Hang" typeface="[^"]*"', f'<a:font script="Hang" typeface="{FONT}"', t)
    else:
        for f in ("Arial", "Calibri", "Consolas", "Times New Roman", "맑은 고딕"):
            t = t.replace(f'typeface="{f}"', f'typeface="{FONT}"')
    if t != s:
        path.write_text(t, encoding="utf8")
if os.path.exists(OUT):
    os.remove(OUT)
os.system(f"cd _un && zip -qXrDy ../{OUT} . && cd .. && rm -rf _un _tmp.pptx")
print("saved", OUT)
