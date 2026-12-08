import copy, json
from pptx import Presentation
from pptx.util import Inches, Emu
from PIL import Image
from pptx.oxml.ns import qn

FIG = "/home/claude/v4/repo/docs/figures/slides_ko/"
POS = json.load(open(FIG + "positions.json"))
prs = Presentation("ref.pptx")
S = prs.slides
IN = 914400


def by_name(slide, name, nth=0):
    hits = [sh for sh in slide.shapes if sh.name == name]
    return hits[nth]


def swap_picture(slide, old_name, path, left, top, width):
    old = by_name(slide, old_name)
    im = Image.open(path)
    h = width * im.height / im.width
    pic = slide.shapes.add_picture(path, Inches(left), Inches(top), Inches(width), Inches(h))
    el = old._element
    el.addprevious(pic._element)                    # 같은 순서 자리에 (마커가 그림 위에 오도록)
    el.getparent().remove(el)
    pic.name = old_name
    return h


def place(sh, x, y, w=None, h=None):
    sh.left, sh.top = Inches(x), Inches(y)
    if w is not None:
        sh.width = Inches(w)
    if h is not None:
        sh.height = Inches(h)


def set_text(sh, lines):
    """첫 문단·첫 run 서식을 유지하며 글자 바꾸기. lines = [str] (문단마다)"""
    tf = sh.text_frame
    ps = list(tf.paragraphs)
    for i, line in enumerate(lines):
        if i < len(ps):
            p = ps[i]
        else:
            new = copy.deepcopy(ps[-1]._p)
            tf._txBody.append(new)
            p = tf.paragraphs[-1]
        runs = p.runs
        runs[0].text = line
        for r in runs[1:]:
            r._r.getparent().remove(r._r)
    for p in list(tf.paragraphs)[len(lines):]:
        p._p.getparent().remove(p._p)


def remove(sh):
    sh._element.getparent().remove(sh._element)


def clone(slide, sh):
    el = copy.deepcopy(sh._element)
    new_id = max(int(x.get("id")) for x in slide.shapes._spTree.iter(qn("p:cNvPr"))) + 1
    el.find(".//" + qn("p:cNvPr")).set("id", str(new_id))    # id 가 겹치면 도형 구분이 안 됨
    slide.shapes._spTree.append(el)
    return slide.shapes[-1]


# ---------------- 6. 핵심 알고리즘: 깊이 분포 그림 교체 ----------------
s = S[5]
x0, y0, W = 0.35, 4.05, 4.45
H = swap_picture(s, "Picture 6", FIG + "depth_distribution.png", x0, y0, W)
l, b, w, h = POS["depth"]
lx = x0 + W * (l + w * 0.35 / 0.8)                  # 35% 점선의 x
top = y0 + H * (1 - (b + h))
place(by_name(s, "figure-target-2"), lx - 0.07, top, 0.14, H * h)
place(by_name(s, "badge-2"), lx + 0.08, top + H * h - 0.3)
set_text(by_name(s, "TextBox 9"), ["사람이 표시한 깜빡임 427회 (7명): 대부분 35%를 기준으로 갈림"])
place(by_name(s, "TextBox 9"), x0, y0 + H + 0.04)
set_text(by_name(s, "TextBox 26"), ["그림: GRID corpus 7명 (CC BY 4.0)  ·  EAR: Soukupová & Čech 2016"])

# ---------------- 7. 연속 깜빡임: 한글 그림 ----------------
s = S[6]
x0, y0, W = 0.3, 2.3, 5.45
H = swap_picture(s, "Picture 3", FIG + "burst_combined.png", x0, y0, W)
pxh = 1070.0
strip = 150.0


def ax_box(bounds, xa, xb):
    l, b, w, h = bounds
    X = lambda v: x0 + W * (l + w * (v - 0.9) / 1.4)
    Y = lambda f: y0 + H * (strip + f * 920) / pxh
    return X(xa), Y(1 - (b + h)), X(xb) - X(xa), Y(1 - b) - Y(1 - (b + h))


for k, name in enumerate(["figure-target-1", "figure-target-2"]):
    bx, by, bw, bh = ax_box(POS["burst"][k], 1.28, 2.08)
    place(by_name(s, name), bx, by, bw, bh)
    place(by_name(s, f"badge-{k + 1}", 0), bx + bw - 0.12, by - 0.12)   # 오른쪽 위 (그림 속 글자 안 가리게)
place(by_name(s, "TextBox 8"), x0, y0 + H + 0.02)

# ---------------- 8. 사람별 깊이: 한글 그림 ----------------
s = S[7]
x0, y0, W = 1.5, 2.3, 7.0
H = swap_picture(s, "Picture 3", FIG + "person_depth.png", x0, y0, W)
P = POS["person"]                                   # 0~3 위 줄, 4~7 아래 줄 (l, b, w, h)


def cols_box(c0, c1):
    l = P[c0][0]
    r = P[c1][0] + P[c1][2]
    t = 1 - (P[c0][1] + P[c0][3]) - 0.075           # 열 제목까지
    btm = 1 - P[4 + c0][1]
    return x0 + W * l - 0.03, y0 + H * t, W * (r - l) + 0.06, H * (btm - t) + 0.02


for k, (c0, c1) in enumerate([(1, 1), (2, 3)]):
    bx, by, bw, bh = cols_box(c0, c1)
    place(by_name(s, f"figure-target-{k + 1}"), bx, by, bw, bh)
    place(by_name(s, f"badge-{k + 1}"), bx - 0.12, by - 0.12)
place(by_name(s, "TextBox 17"), x0, y0 + H + 0.02)
set_text(by_name(s, "TextBox 17"), ["GRID corpus s2·s7·s9 (CC BY 4.0)  ·  깊이 = 최소 EAR ÷ 평소 EAR,  35% 미만 파랑 · 이상 주황"])

# ---------------- 12. 시연: 녹화 칸 빼고 '화면 읽는 법' ----------------
s = S[11]
set_text(by_name(s, "TextBox 16"), ["보통 깜빡임 · 반만 감기 → 그래프의 파랑/주황 점"])
remove(by_name(s, "Rectangle 24"))
remove(by_name(s, "TextBox 25"))
remove(by_name(s, "TextBox 26"))
head = clone(s, by_name(s, "TextBox 11"))
set_text(head, ["화면 읽는 법"])
place(head, 4.8, 4.75)
legend = ["휴식 알림 띠 · 최근 5분 분당 횟수·불완전 비율로 판단",
          "EAR 그래프 · 파랑 점 = 깜빡임, 주황 점 = 불완전",
          "분당 횟수 · 불완전 비율 (최근 60초)"]
for k, t in enumerate(legend):
    y = 5.15 + k * 0.45
    bd = clone(s, by_name(s, f"badge-{k + 1}"))
    place(bd, 4.86, y + 0.08)
    tx = clone(s, by_name(s, "TextBox 13"))
    set_text(tx, [t])
    place(tx, 5.2, y, 4.5, 0.4)
notes = s.notes_slide.notes_text_frame
notes.text = notes.text.split("\n[준비]")[0] + "\n[준비] 시연이 실패할 때를 대비해 녹화 영상을 같이 준비."

# ---------------- 13. 한계: '→' 줄은 앞 줄의 이어지는 설명 ----------------
s = S[12]
for sh in s.shapes:
    if sh.has_text_frame:
        for p in sh.text_frame.paragraphs:
            if p.runs and p.runs[0].text.startswith("•  →"):
                p.runs[0].text = "    " + p.runs[0].text[3:]

prs.save("blink_monitor_presentation.pptx")
print("saved")
