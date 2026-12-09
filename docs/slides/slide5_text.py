"""5번 슬라이드(Goal & Contribution): 박스·화살표·배지 제거, 들여쓰기 글 목록으로 교체."""
import sys, copy
from pptx import Presentation
from pptx.util import Inches, Pt
from lxml import etree
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
src, dst = sys.argv[1], sys.argv[2]
p = Presentation(src); s = p.slides[4]
for sh in list(s.shapes):
    if sh.shape_id >= 4:
        sh._element.getparent().remove(sh._element)

ACC, BODY, DARK = '2E5C99', '506074', '152437'
# (level, [(text, bold, color)])
items = [
 (0, [('기존 웹캠 깜빡임 측정', True, ACC)]),
 (1, [('분당 횟수만 측정, 눈이 완전히 감겨야 깜빡임 1회로 집계', False, BODY)]),
 (1, [('사람마다 다른 눈 크기 미반영, 검출 정확도 보고 없음 (예: IJERPH 2023 실생활 웹캠 측정)', False, BODY)]),
 (0, [('본 프로젝트의 차별점', True, ACC)]),
 (1, [('불완전 깜빡임까지 구분', True, DARK), (' : 감긴 깊이 = 최소 EAR ÷ 평소 EAR, 35% 이상 남으면 불완전', False, BODY)]),
 (1, [('사람별 보정', True, DARK), (' : 시작 직후 3초간 평소 눈 크기 측정 후 정규화 → 눈 크기·거리와 무관', False, BODY)]),
 (1, [('공개 데이터로 정확도 검증', True, DARK), (' : 3종 데이터에서 정밀도·재현율 측정, F1 0.93 ~ 0.99', False, BODY)]),
 (1, [('실사용 흐름 구현', True, DARK), (' : 얼굴 가이드 → 보정 → 감지 / 일시정지 → 분석 화면', False, BODY)]),
 (0, [('범위', True, ACC)]),
 (1, [('진단 도구 아님, 측정 결과 제시 및 휴식 권고 도구', False, BODY)]),
]
tb = s.shapes.add_textbox(Inches(0.53), Inches(2.0), Inches(12.0), Inches(4.2))
tb.name = 'goal-text'
tf = tb.text_frame; tf.word_wrap = True
bp = tf._txBody.find(f'{{{A}}}bodyPr')
for k in ('lIns','tIns','rIns','bIns'): bp.set(k, '0')
first = True
for lvl, runs in items:
    para = tf.paragraphs[0] if first else tf.add_paragraph()
    pPr = para._p.get_or_add_pPr()
    size = 1200 if lvl == 0 else 1100
    indent = 0 if lvl == 0 else 320040
    pPr.set('marL', str(indent + 228600)); pPr.set('indent', str(-228600))
    # 문단 간격: 상위 항목 앞을 넓게
    sb = etree.SubElement(pPr, f'{{{A}}}spcBef'); etree.SubElement(sb, f'{{{A}}}spcPts').set('val', '0' if first else ('2000' if lvl == 0 else '800'))
    bc = etree.SubElement(pPr, f'{{{A}}}buClr'); etree.SubElement(bc, f'{{{A}}}srgbClr').set('val', ACC)
    etree.SubElement(pPr, f'{{{A}}}buSzPct').set('val', '100000')
    etree.SubElement(pPr, f'{{{A}}}buFont').set('typeface', 'Arial')
    etree.SubElement(pPr, f'{{{A}}}buChar').set('char', '•')
    for t, b, c in runs:
        r = para.add_run(); r.text = t
        rPr = r._r.get_or_add_rPr(); rPr.set('sz', str(size)); rPr.set('b', '1' if b else '0')
        f = etree.SubElement(rPr, f'{{{A}}}solidFill'); etree.SubElement(f, f'{{{A}}}srgbClr').set('val', c)
    first = False
sp = tb._element; st = sp.find('{http://schemas.openxmlformats.org/presentationml/2006/main}style')
if st is not None: sp.remove(st)
p.save(dst)
