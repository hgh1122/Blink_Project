"""글자 크기 규칙: 본문 기본 12pt, 작은 글씨는 11 · 10 · 9 · 8 로 1pt씩 (소수점 크기 없앰).
제목·글머리 자리표시자와 강조 숫자(16pt 이상, 15pt 결과 수치)는 그대로. 글꼴은 Noto Sans KR 하나."""
import math, sys
from pptx import Presentation
from pptx.oxml.ns import qn

SRC, OUT = sys.argv[1], sys.argv[2]
prs = Presentation(SRC)
changed = {}


def rule(v, name):
    if v >= 16 or (v == 15 and "metric" in name):
        return v
    return max(8, min(12, math.floor(v)))


def walk(el, name):
    for tag in ("a:rPr", "a:defRPr", "a:endParaRPr"):
        for r in el.iter(qn(tag)):
            sz = r.get("sz")
            if sz is None:
                continue
            v = int(sz) / 100
            nv = rule(v, name)
            if nv != v:
                r.set("sz", str(int(nv * 100)))
                changed[(v, nv)] = changed.get((v, nv), 0) + 1
            for f in ("a:latin", "a:ea", "a:cs"):            # 다른 글꼴이 지정돼 있으면 통일
                for t in r.findall(qn(f)):
                    if not t.get("typeface", "").startswith("+"):
                        t.set("typeface", "Noto Sans KR")


for s in prs.slides:
    for sh in s.shapes:
        if sh.is_placeholder:
            continue
        walk(sh._element, sh.name)
prs.save(OUT)
for k, v in sorted(changed.items()):
    print(f"{k[0]:>5} → {k[1]:>4} : {v}")
