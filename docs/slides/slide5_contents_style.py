"""5번 슬라이드 글 목록을 2번(CONTENTS) 타이포그래피로 통일: 점 불릿 제거, 번호 8FADD1 Bold, 본문 36475D."""
import sys
from pptx import Presentation
from pptx.util import Inches
from lxml import etree
A='http://schemas.openxmlformats.org/drawingml/2006/main'
src,dst=sys.argv[1],sys.argv[2]
p=Presentation(src); s=p.slides[4]
for sh in list(s.shapes):
    if sh.name=='goal-text': sh._element.getparent().remove(sh._element)
NUM,TXT,STRONG='8FADD1','36475D','152437'
H=1400; B=1200
items=[
 ('h',[('01',True,NUM,H),('    기존 웹캠 깜빡임 측정',True,TXT,H)]),
 ('i',[('분당 횟수만 측정, 눈이 완전히 감겨야 깜빡임 1회로 집계',False,TXT,B)]),
 ('i',[('사람마다 다른 눈 크기 미반영, 검출 정확도 보고 없음 (예: IJERPH 2023)',False,TXT,B)]),
 ('h',[('02',True,NUM,H),('    본 프로젝트의 차별점',True,TXT,H)]),
 ('i',[('불완전 깜빡임까지 구분',True,STRONG,B),('  감긴 깊이 = 최소 EAR ÷ 평소 EAR, 35% 이상 남으면 불완전',False,TXT,B)]),
 ('i',[('사람별 보정',True,STRONG,B),('  시작 직후 3초간 평소 눈 크기 측정 후 정규화, 눈 크기·거리와 무관',False,TXT,B)]),
 ('i',[('공개 데이터로 정확도 검증',True,STRONG,B),('  3종 데이터에서 정밀도·재현율 측정, F1 0.93 ~ 0.99',False,TXT,B)]),
 ('i',[('실사용 흐름 구현',True,STRONG,B),('  얼굴 가이드 → 보정 → 감지 / 일시정지 → 분석 화면',False,TXT,B)]),
 ('h',[('03',True,NUM,H),('    범위',True,TXT,H)]),
 ('i',[('진단 도구 아님, 측정 결과 제시 및 휴식 권고 도구',False,TXT,B)]),
]
tb=s.shapes.add_textbox(Inches(0.53),Inches(2.05),Inches(12.0),Inches(4.2)); tb.name='goal-text'
tf=tb.text_frame; tf.word_wrap=True
bp=tf._txBody.find(f'{{{A}}}bodyPr')
for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
IND=int(0.46*914400)   # 하위 항목은 번호 폭만큼 들여 제목 글자와 정렬
for i,(kind,runs) in enumerate(items):
    para=tf.paragraphs[0] if i==0 else tf.add_paragraph()
    pPr=para._p.get_or_add_pPr(); pPr.set('marL','0' if kind=='h' else str(IND)); pPr.set('indent','0')
    ls=etree.SubElement(pPr,f'{{{A}}}lnSpc'); etree.SubElement(ls,f'{{{A}}}spcPct').set('val','120000')
    sb=etree.SubElement(pPr,f'{{{A}}}spcBef'); etree.SubElement(sb,f'{{{A}}}spcPts').set('val','0' if i==0 else ('2000' if kind=='h' else ('600' if items[i-1][0]=='h' else '400')))
    etree.SubElement(pPr,f'{{{A}}}buNone')
    for t,b,c,sz in runs:
        r=para.add_run(); r.text=t; rPr=r._r.get_or_add_rPr()
        rPr.set('lang','ko-KR'); rPr.set('sz',str(sz)); rPr.set('b','1' if b else '0')
        f=etree.SubElement(rPr,f'{{{A}}}solidFill'); etree.SubElement(f,f'{{{A}}}srgbClr').set('val',c)
p.save(dst)
