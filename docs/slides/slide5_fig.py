"""5번: 사용자 3번 형식 — 설명글은 소제목 블록, 그림 3 = (d) 개방도 그래프 + (a)(b)(c) 실사 눈 사진."""
import sys
from pptx import Presentation
from pptx.util import Inches
code=open('concise.py').read().split('T,SUB=')[0].replace('src,dst=sys.argv[1],sys.argv[2]','src=dst=None').replace("prs=Presentation(src); S=prs.slides","")
ns={}; exec(code,ns)
q,etree,runs,P=ns['q'],ns['etree'],ns['runs'],ns['P']
prs=Presentation(sys.argv[1]); s=prs.slides[4]
ns['keep_only'](s,{'Title 1','Content Placeholder 2'})
ph=[x for x in s.shapes if x.name=='Content Placeholder 2'][0]
ph.left,ph.top,ph.width,ph.height=Inches(0.43),Inches(1.07),Inches(12.35),Inches(1.75)
tb=ph._element.find(f'{{{P}}}txBody'); bp=tb.find(q('bodyPr'))
for c in list(bp): bp.remove(c)
for p in tb.findall(q('p')): tb.remove(p)
def para(t,sz,bullet):
    p=etree.SubElement(tb,q('p')); pPr=etree.SubElement(p,q('pPr')); pPr.set('lvl','1')
    if not bullet: pPr.set('marL','341313'); pPr.set('indent','0')
    etree.SubElement(pPr,q('buClrTx'))
    if not bullet: etree.SubElement(pPr,q('buNone'))
    runs(p,t,sz)
para("목표: 웹캠으로 횟수와 함께 **'얼마나 완전히'** 감는지 측정",1800,False)
para('눈 개방도가 일정하면 뜬 상태 (a), 아래로 떨어졌다 돌아오면 **깜빡임 1회** (b)',1600,True)
para('떨어진 깊이가 얕으면 **불완전 폐안**으로 구분 (c)',1600,True)
para('사람별 자동 보정 · 공개 데이터로 정확도 검증 · 진단이 아닌 휴식 권고 도구',1600,True)
def label(x,y,t):
    b=s.shapes.add_textbox(Inches(x),Inches(y),Inches(0.4),Inches(0.3)); b.name='panel-'+t
    tf=b.text_frame; bp=tf._txBody.find(q('bodyPr'))
    for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
    runs(tf.paragraphs[0]._p,'**'+t+'**',1200)
Y,PH,GAP=2.95,1.02,0.12
HH=3*PH+2*GAP
GX=1.0
g=s.shapes.add_picture('fig3_ear.png',Inches(GX),Inches(Y),height=Inches(HH)); g.name='fig-ear'
label(GX-0.42,Y,'(d)')
PX=GX+g.width/914400+0.55
for i,(f,t) in enumerate([('g_open.jpg','(a)'),('g_full.jpg','(b)'),('g_part.jpg','(c)')]):
    yy=Y+i*(PH+GAP)
    p=s.shapes.add_picture(f,Inches(PX),Inches(yy),Inches(PH*2.6),Inches(PH)); p.name='eye'+t
    label(PX-0.42,yy,t)
right=PX+PH*2.6
cap=s.shapes.add_textbox(Inches(GX-0.42),Inches(Y+HH+0.15),Inches(right-GX+0.42),Inches(0.5)); cap.name='figure-caption'
tf=cap.text_frame; tf.word_wrap=True; bp=tf._txBody.find(q('bodyPr'))
for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
runs(tf.paragraphs[0]._p,'**그림 3.** (a) 뜬 눈, (b) 깜빡임 (완전히 감음), (c) 불완전 폐안.  '
     '(d) 같은 영상 약 11초 동안 측정한 눈 개방도 — 표시점이 (a)~(c) 장면 (Talking Face 영상, FGNet)',1200)
prs.save(sys.argv[2])
