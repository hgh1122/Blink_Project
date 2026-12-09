"""5번 (사용자 3번 형식): 소제목 블록 설명 + 그림 3. 그래프 점(도형·색 구분) ↔ 사진(같은 색 테두리) 꺾은선 연결.
(a) 뜬 눈 ○초록, (b) 불완전 폐안 △주황, (c) 완전히 감음 □빨강 — 사진은 점 높이 순서(위→아래)로 배치해 선이 교차하지 않음."""
import sys, json
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
code=open('concise.py').read().split('T,SUB=')[0].replace('src,dst=sys.argv[1],sys.argv[2]','src=dst=None').replace("prs=Presentation(src); S=prs.slides","")
ns={}; exec(code,ns)
q,etree,runs,P=ns['q'],ns['etree'],ns['runs'],ns['P']
M=json.load(open('fig3_map.json'))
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
para('눈 개방도가 일정하면 뜬 상태 (a)',1600,True)
para('얕게 떨어졌다 돌아오면 **불완전 폐안** (b), 깊게 떨어지면 **완전한 깜빡임** (c)',1600,True)
para('사람별 자동 보정 · 공개 데이터로 정확도 검증 · 진단이 아닌 휴식 권고 도구',1600,True)
def label(x,y,t):
    b=s.shapes.add_textbox(Inches(x),Inches(y),Inches(0.4),Inches(0.3)); b.name='panel-'+t
    tf=b.text_frame; bp=tf._txBody.find(q('bodyPr'))
    for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
    runs(tf.paragraphs[0]._p,'**'+t+'**',1200)
Y,PH,GAP=2.95,1.02,0.12
HH=3*PH+2*GAP; GX=1.0
g=s.shapes.add_picture('fig3_ear.png',Inches(GX),Inches(Y),height=Inches(HH)); g.name='fig-ear'
sc=HH/M['fig'][1]
def X(v): return GX+v*sc
def Yy(v): return Y+v*sc
label(GX-0.42,Y,'(d)')
PX=GX+g.width/914400+0.75
COL={'a':'2E8B57','b':'E07B00','c':'C0392B'}
photos=[('a','g_open.jpg'),('b','g_part.jpg'),('c','g_full.jpg')]
pc={}
for i,(k,f) in enumerate(photos):
    yy=Y+i*(PH+GAP)
    p=s.shapes.add_picture(f,Inches(PX),Inches(yy),Inches(PH*2.6),Inches(PH)); p.name='eye-'+k
    p.line.color.rgb=RGBColor.from_string(COL[k]); p.line.width=Pt(2.25)
    label(PX-0.42,yy,f'({k})'); pc[k]=yy+PH/2
# 꺾은선: 점 → 그래프 바깥 차선(위/아래) → 그래프와 사진 사이 세로 통로 → 사진 왼쪽 가장자리
R=X(M['right'])
ch={'a':R+0.12,'b':R+0.30,'c':R+0.48}
lane={'a':Yy(M['lane']['top']),'b':Yy(M['lane']['mid']),'c':Yy(M['lane']['bot'])}
for k in 'abc':
    x0,y0=X(M['pts'][k][0]),Yy(M['pts'][k][1])
    path=[(x0,lane[k]),(ch[k],lane[k]),(ch[k],pc[k]),(PX-0.03,pc[k])]
    ff=s.shapes.build_freeform(Inches(x0),Inches(y0+(-0.09 if k=='a' else 0.09)),scale=1.0)
    ff.add_line_segments([(Inches(a),Inches(b)) for a,b in path],close=False)
    sh=ff.convert_to_shape(); sh.name='link-'+k
    sh.fill.background(); sh.line.color.rgb=RGBColor.from_string(COL[k]); sh.line.width=Pt(1.25)
    st=sh._element.find(f'{{{P}}}style')
    if st is not None: sh._element.remove(st)
right=PX+PH*2.6
cap=s.shapes.add_textbox(Inches(GX-0.42),Inches(Y+HH+0.15),Inches(right-GX+0.42),Inches(0.5)); cap.name='figure-caption'
tf=cap.text_frame; tf.word_wrap=True; bp=tf._txBody.find(q('bodyPr'))
for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
runs(tf.paragraphs[0]._p,'**그림 3.** (a) 뜬 눈, (b) 불완전 폐안, (c) 깜빡임 (완전히 감음).  '
     '(d) 같은 영상 약 11초 동안 측정한 눈 개방도 — 표시점이 (a)~(c) 장면 (Talking Face 영상, FGNet)',1200)
prs.save(sys.argv[2])
