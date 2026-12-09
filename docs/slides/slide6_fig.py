"""6번 System Architecture: 논문식 블록도 (검은 가는 선·화살표 + 이미지), 상태 머신·통계도 논문식으로."""
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
code=open('concise.py').read().split('T,SUB=')[0].replace('src,dst=sys.argv[1],sys.argv[2]','src=dst=None').replace("prs=Presentation(src); S=prs.slides","")
ns={}; exec(code,ns)
q,etree,runs,P=ns['q'],ns['etree'],ns['runs'],ns['P']
prs=Presentation(sys.argv[1]); s=prs.slides[5]
ns['keep_only'](s,{'Title 1','Content Placeholder 2'})
# --- 설명글: 소제목 블록 한 곳
ph=[x for x in s.shapes if x.name=='Content Placeholder 2'][0]
ph.left,ph.top,ph.width,ph.height=Inches(0.43),Inches(1.07),Inches(12.35),Inches(1.35)
tb=ph._element.find(f'{{{P}}}txBody'); bp=tb.find(q('bodyPr'))
for c in list(bp): bp.remove(c)
for p in tb.findall(q('p')): tb.remove(p)
def para(t,sz,bullet):
    p=etree.SubElement(tb,q('p')); pPr=etree.SubElement(p,q('pPr')); pPr.set('lvl','1')
    if not bullet: pPr.set('marL','341313'); pPr.set('indent','0')
    etree.SubElement(pPr,q('buClrTx'))
    if not bullet: etree.SubElement(pPr,q('buNone'))
    runs(p,t,sz)
para('웹캠 한 대로 프레임마다 처리하는 **실시간 구조**',1800,False)
para('얼굴 랜드마크 → 눈 개방도(EAR) → **깜빡임 상태 머신** → 통계 · 휴식 알림',1600,True)
para('수업 연계: 10장 동적 비전(랜드마크) · 6장 비전 에이전트(상태 머신) · 8장 CNN(비교 실험)',1600,True)

BLACK=RGBColor(0,0,0)
def nostyle(sh):
    st=sh._element.find(f'{{{P}}}style')
    if st is not None: sh._element.remove(st)
def txt(tf,lines,sz,bold_first=False,align=PP_ALIGN.CENTER):
    tf.word_wrap=True
    bp=tf._txBody.find(q('bodyPr'))
    for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
    for i,l in enumerate(lines):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.alignment=align
        runs(p._p,('**'+l+'**') if (bold_first and i==0) else l,sz)
def box(x,y,w,h,lines,sz=1200,name='box',dash=False,bold_first=True,shape=MSO_SHAPE.RECTANGLE):
    b=s.shapes.add_shape(shape,Inches(x),Inches(y),Inches(w),Inches(h)); b.name=name; nostyle(b)
    b.fill.background(); b.line.color.rgb=BLACK; b.line.width=Pt(1)
    if dash: b.line.dash_style=7
    if lines:
        txt(b.text_frame,lines,sz,bold_first); b.text_frame.vertical_anchor=MSO_ANCHOR.MIDDLE
    return b
def label(x,y,w,h,lines,sz=1000,align=PP_ALIGN.CENTER,name='lbl',bold_first=False):
    t=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)); t.name=name
    txt(t.text_frame,lines,sz,bold_first,align); return t
def arrow(x1,y1,x2,y2,name='arrow'):
    c=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Inches(x1),Inches(y1),Inches(x2),Inches(y2)); c.name=name
    c.line.color.rgb=BLACK; c.line.width=Pt(1)
    ln=c.line._get_or_add_ln(); te=etree.SubElement(ln,q('tailEnd')); te.set('type','triangle'); te.set('w','med'); te.set('len','med')
    nostyle(c); return c
def pic(f,x,y,w=None,h=None,name='img'):
    p=s.shapes.add_picture(f,Inches(x),Inches(y),Inches(w) if w else None,Inches(h) if h else None); p.name=name; return p

CY=4.55                    # 주 흐름 가운데 높이
BH=1.0                     # 상자 높이
x=0.45
# (1) 입력 프레임
p=pic('a_input.png',x,CY-0.58,w=1.4,name='img-input'); label(x,CY+0.64,1.4,0.25,['웹캠 프레임'],1000)
x+=1.4; arrow(x+0.03,CY,x+0.3,CY); x+=0.3
# (2) 얼굴 랜드마크
box(x,CY-BH/2,1.4,BH,['얼굴 랜드마크','MediaPipe','478점'],name='box-landmark'); x+=1.4
arrow(x,CY,x+0.25,CY); x+=0.25
# (3) 눈 6점 이미지
p=pic('a_eye.png',x,CY-0.38,w=1.2,name='img-eye'); label(x,CY+0.45,1.2,0.25,['눈 주변 6점 × 2'],1000); x+=1.2
arrow(x+0.03,CY,x+0.25,CY); x+=0.25
# (4) EAR 계산
box(x,CY-BH/2,1.4,BH,['눈 개방도','EAR =','세로 ÷ 가로'],name='box-ear'); x+=1.4
arrow(x,CY,x+0.55,CY); label(x,CY-0.3,0.55,0.25,['EAR(t)'],1000); x+=0.55
# (5) 상태 머신 영역
RX,RY,RW,RH=x,3.3,4.05,2.6
box(RX,RY,RW,RH,None,name='region-fsm')
label(RX+0.1,RY+0.07,2.5,0.25,['깜빡임 상태 머신'],1100,PP_ALIGN.LEFT,bold_first=True)
D=0.82
def state(cx,cy,t,name):
    b=box(cx-D/2,cy-D/2,D,D,[t],1100,name=name,shape=MSO_SHAPE.OVAL,bold_first=False)
    return b
oc=(RX+0.75,RY+1.1); cc=(RX+3.3,RY+1.1); wc=(RX+2.02,RY+2.13)
state(*oc,'열림','st-open'); state(*cc,'닫힘','st-closed'); state(wc[0],wc[1],'대기','st-wait')
r=D/2
arrow(oc[0]+r-0.02,oc[1]-0.14,cc[0]-r+0.02,cc[1]-0.14,'t-open-close')
label(oc[0]+r,oc[1]-0.43,cc[0]-oc[0]-2*r,0.22,['EAR < 닫힘 기준'],1000)
arrow(cc[0]-r+0.02,cc[1]+0.14,oc[0]+r-0.02,oc[1]+0.14,'t-close-open')
label((oc[0]+cc[0])/2-0.65,oc[1]+0.2,1.3,0.4,['EAR > 열림 기준','→ 깜빡임 1회'],1000)
import math
def edge(c1,c2,rr=r):
    dx,dy=c2[0]-c1[0],c2[1]-c1[1]; L=math.hypot(dx,dy)
    return (c1[0]+dx/L*rr,c1[1]+dy/L*rr),(c2[0]-dx/L*rr,c2[1]-dy/L*rr)
a,b=edge(cc,wc); arrow(a[0],a[1],b[0],b[1],'t-close-wait')
label(cc[0]-0.15,RY+1.75,0.9,0.4,['0.5초 초과','얼굴 놓침'],1000,PP_ALIGN.LEFT)
a,b=edge(wc,oc); arrow(a[0],a[1],b[0],b[1],'t-wait-open')
label(RX+0.08,RY+1.85,1.0,0.22,['EAR > 열림 기준'],1000,PP_ALIGN.LEFT)
# 보정 → 상태 머신 (위에서 들어오는 기준값)
box(RX+0.9,2.55,2.25,0.5,['사용자 보정 (시작 3초)','평소 EAR = 기준값'],1000,name='box-calib',bold_first=False)
arrow(RX+2.025,3.05,RX+2.025,RY,'arrow-calib')
x=RX+RW
arrow(x,CY,x+0.35,CY,'arrow-out'); x+=0.35
# (6) 통계 · 알림 + 논문식 미니 그래프
bx=x; box(bx,CY-BH/2,1.5,BH,['통계 · 알림','최근 5분 분당 횟수','불완전 비율'],1000,name='box-stats')
pic('a_stats.png',bx-0.05,CY+0.62,w=1.6,name='img-stats')
cap=s.shapes.add_textbox(Inches(0.45),Inches(6.35),Inches(12.4),Inches(0.5)); cap.name='figure-caption'
tf=cap.text_frame; tf.word_wrap=True; bp=tf._txBody.find(q('bodyPr'))
for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
runs(tf.paragraphs[0]._p,'**그림 4.** 시스템 구조. 시작 3초의 평소 EAR을 기준값으로 상태 머신이 깜빡임 판정(감긴 깊이로 완전/불완전 구분), '
     '최근 5분 분당 횟수가 기준선(점선) 아래로 내려가면 휴식 알림 (오른쪽 아래 예시)',1200)
prs.save(sys.argv[2])
