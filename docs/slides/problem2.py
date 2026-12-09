"""문제 제기 2번째 장 (4번): 사용자가 고친 3번을 복제해 같은 서식으로 — 왼쪽 숫자 카드, 오른쪽 논문 Figure 3"""
import copy
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn

prs = Presentation("dup.pptx")
s = prs.slides[3]
get = lambda n: next(sh for sh in s.shapes if sh.name == n)
IN = 914400


def keep_first(p, text):
    """문단의 첫 run 서식으로 글자 바꾸고 나머지 run 지움"""
    runs = p.runs
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def two_part(sh, main, sub):
    """'큰 이름 ↵ 작은 회색 설명' 상자: 큰 쪽 첫 run, 작은 쪽 첫 run 서식을 살려 글자만 바꿈"""
    p = sh.text_frame.paragraphs[0]
    runs = p.runs
    big = [r for r in runs if r.font.size is None or r.font.size >= Pt(14)]
    small = [r for r in runs if r.font.size is not None and r.font.size < Pt(14)]
    big[0].text = main
    for r in big[1:]:
        r._r.getparent().remove(r._r)
    small[0].text = sub
    for r in small[1:]:
        r._r.getparent().remove(r._r)
    if p._p.find(qn("a:br")) is None:                 # 줄바꿈이 없으면 작은 설명 앞에 하나 넣음
        br = p._p.makeelement(qn("a:br"), {})
        small[0]._r.addprevious(br)


# ---- 제목 아래 2줄 (서식 그대로) ----
ph = get("Content Placeholder 2").text_frame.paragraphs
keep_first(ph[0], "깜빡임 횟수만으로는 부족하고, 완전성은 재기 어렵다")
keep_first(ph[1], "사람마다 횟수 차이가 크고, 불완전 폐안은 지금까지 전용 장비로만 측정")

# ---- 그림: Figure 1 → Figure 3 (오른쪽) ----
old = get("chu2014-figure1")
fw = 6.2
pic = s.shapes.add_picture("chu2014_fig3.jpg", Inches(6.75), Inches(2.5), Inches(fw))
old._element.addprevious(pic._element)
old._element.getparent().remove(old._element)
pic.name = "chu2014-figure3"
cap = get("fig-label")
p = cap.text_frame.paragraphs[0]
runs = p.runs
plain = runs[0]; bold = next(r for r in runs if r.font.bold)
plain.text = "사람별 평균 분당 깜빡임과 건조 증상 점수(OSDI): "
bold.text = "사람마다 약 2 ~ 34회로 제각각"
for r in runs:
    if r is not plain and r is not bold:
        r._r.getparent().remove(r._r)
cap.left, cap.top, cap.width = Inches(6.75), Inches(2.5 + fw * 950 / 1800 + 0.12), Inches(fw)
cap.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER

# ---- 숫자 카드: 오른쪽 → 왼쪽, 사진 빼고 ----
dx = Inches(0.5) - get("key-card").left
for n in ("key-card", "key-label", "key-name-1", "key-value-1", "key-name-2", "key-value-2"):
    sh = get(n)
    sh.left = sh.left + dx
get("key-card").width = Inches(5.75)
get("photo-circle")._element.getparent().remove(get("photo-circle")._element)
keep_first(get("key-label").text_frame.paragraphs[0], "지금까지의 한계")
two_part(get("key-name-1"), "사람마다 다른 깜빡임 횟수", " 화면 · 종이 각 25명")
keep_first(get("key-value-1").text_frame.paragraphs[0], "약 2 ~ 34회/분")
two_part(get("key-name-2"), "불완전 폐안 측정 방법", "  연구에서 쓰는 방법")
keep_first(get("key-value-2").text_frame.paragraphs[0], "영상 판독 · 전용 장비")
for n in ("key-value-1", "key-value-2", "key-name-1", "key-name-2"):
    get(n).width = Inches(5.2)                          # 왼쪽으로 옮기며 넓혀 줄바꿈 방지

# 카드 아래 한 줄 (다음 장으로 넘기는 질문)
q = copy.deepcopy(get("key-label")._element)
s.shapes._spTree.append(q)
qs = s.shapes[-1]
qs.name = "key-question"
new_id = max(int(x.get("id")) for x in s.shapes._spTree.iter(qn("p:cNvPr"))) + 1
q.find(".//" + qn("p:cNvPr")).set("id", str(new_id))
card = get("key-card")
qs.left, qs.top, qs.width = card.left, card.top + card.height + Inches(0.2), card.width
r = qs.text_frame.paragraphs[0].runs[0]
r.text = "→ 일반 웹캠으로, 실시간으로 잴 수 있을까?"
r.font.size = Pt(16); r.font.color.rgb = RGBColor.from_string("152437")

# ---- 출처 (APA) ----
src = get("source")
p = src.text_frame.paragraphs[0]
runs = p.runs
runs[0].text = "Chu, C. A., Rosenfield, M., & Portello, J. K. (2014). Blink patterns: reading from a computer screen versus hard copy. "
runs[1].text = "Optometry and Vision Science"
runs[2].text = ", "
runs[3].text = "91"
runs[4].text = "(3), 297-302. Figure 3."
s.notes_slide.notes_text_frame.text = (
    "같은 논문에서 사람마다 분당 깜빡임 횟수가 2회에서 34회까지 크게 달랐고, 건조 증상 점수와도 뚜렷한 관계가 없었습니다. "
    "그래서 횟수 하나로는 판단하기 어렵고, 얼마나 완전히 감는지를 봐야 합니다. 그런데 불완전 폐안은 지금까지 사람이 영상을 판독하거나 "
    "적외선·간섭계 같은 전용 장비로만 잴 수 있었습니다. 그래서 일반 웹캠으로 실시간으로 재 보기로 했습니다.\n"
    "[질문 대비] Figure 3의 경향(증상 많을수록 더 자주 깜빡임)은 유의하지 않음 (r = 0.231, p = 0.106).")
prs.save("demo_problem2.pptx")
print("saved")
