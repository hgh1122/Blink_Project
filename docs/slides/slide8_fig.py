"""8번: 설명글은 소제목 블록, 그림 5 = (a) 문제 영상 클립(GRID s1, 0.25배속) + (b) Before/After 그래프."""
import sys
from pptx import Presentation
from pptx.util import Inches
code=open('concise.py').read().split('T,SUB=')[0].replace('src,dst=sys.argv[1],sys.argv[2]','src=dst=None').replace("prs=Presentation(src); S=prs.slides","")
ns={}; exec(code,ns)
q,etree,runs,P=ns['q'],ns['etree'],ns['runs'],ns['P']
prs=Presentation(sys.argv[1]); s=prs.slides[7]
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
para('어려웠던 점 ① 빠른 **연속 깜빡임**을 1번으로 인식',1800,False)
para('다 뜨기 전에 다시 감는 연속 깜빡임 (a) → 긴 감음 1번으로 보고 버림 (Before)',1600,True)
para('다시 뜨다 감는 지점에서 **분할** → 3번을 각각 집계 (After)',1600,True)
para('EAR_new = EAR ÷ EAR_avg (평소 값으로 나눈 개방도)',1600,True)
def label(x,y,t):
    b=s.shapes.add_textbox(Inches(x),Inches(y),Inches(0.4),Inches(0.3)); b.name='panel-'+t
    tf=b.text_frame; bp=tf._txBody.find(q('bodyPr'))
    for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
    runs(tf.paragraphs[0]._p,'**'+t+'**',1200)
Y=3.0; VH=2.9; VW=VH*560/450
x0=2.0
mv=s.shapes.add_movie('burst_s1_slow.mp4',Inches(x0),Inches(Y+0.15),Inches(VW),Inches(VH),poster_frame_image='poster.png',mime_type='video/mp4')
mv.name='clip-burst'; label(x0-0.42,Y,'(a)')
gx=x0+VW+0.75; GH=3.2
g=s.shapes.add_picture('burst_before_after_v2.png',Inches(gx),Inches(Y),height=Inches(GH)); g.name='fig-burst'
label(gx-0.42,Y,'(b)')
right=gx+g.width/914400
cap=s.shapes.add_textbox(Inches(x0-0.42),Inches(Y+GH+0.15),Inches(right-x0+0.42),Inches(0.5)); cap.name='figure-caption'
tf=cap.text_frame; tf.word_wrap=True; bp=tf._txBody.find(q('bodyPr'))
for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
runs(tf.paragraphs[0]._p,'**그림 5.** (a) 문제 영상: 0.9~2.3초 연속 깜빡임 3회 (0.25배속, 클릭 시 재생).  '
     '(b) 같은 구간의 EAR_new — Before: 0회, After: 3회 (GRID corpus s1, CC BY 4.0)',1200)
prs.save(sys.argv[2])
