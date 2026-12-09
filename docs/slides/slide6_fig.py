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
ph.left,ph.top,ph.width,ph.height=Inches(0.43),Inches(1.07),Inches(12.35),Inches(1.0)
tb=ph._element.find(f'{{{P}}}txBody'); bp=tb.find(q('bodyPr'))
for c in list(bp): bp.remove(c)
for p in tb.findall(q('p')): tb.remove(p)
def para(t,sz,bullet):
    p=etree.SubElement(tb,q('p')); pPr=etree.SubElement(p,q('pPr')); pPr.set('lvl','1')
    if not bullet: pPr.set('marL','341313'); pPr.set('indent','0')
    etree.SubElement(pPr,q('buClrTx'))
    if not bullet: etree.SubElement(pPr,q('buNone'))
    runs(p,t,sz)
para('웹캠 프레임마다 **눈 개방도(EAR)**를 계산해 깜빡임 판정 → 통계 · 휴식 알림',1800,False)
para('시작 3초의 평소 눈 크기로 사람별 기준 보정',1600,True)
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


CY=4.45; BH=0.95
# 처리 | 화면 구분 점선 (참고 그림의 Server | Client)
DXL=10.55
ln=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Inches(DXL),Inches(2.3),Inches(DXL),Inches(5.55)); ln.name='split-line'
ln.line.color.rgb=BLACK; ln.line.width=Pt(0.75); ln.line.dash_style=7; nostyle(ln)
label(DXL-1.0,2.2,0.92,0.25,['처리'],1100,PP_ALIGN.RIGHT); label(DXL+0.08,2.2,0.92,0.25,['화면'],1100,PP_ALIGN.LEFT)
# 입력
pic('a_input.png',0.35,CY-0.55,w=1.3,name='img-input'); label(0.35,CY+0.62,1.3,0.25,['웹캠 프레임'],1000)
arrow(1.68,CY,2.05,CY)
# 큰 처리 상자
BX,BY,BW,BH2=2.05,3.4,8.25,1.95
box(BX,BY,BW,BH2,None,name='region-proc')
label(BX+BW-3.1,BY+0.07,3.0,0.25,['Blink Monitor (프레임마다)'],1100,PP_ALIGN.RIGHT)
x=BX+0.25
box(x,CY-BH/2,1.2,BH,['얼굴','랜드마크'],1200,name='box-landmark',bold_first=False); x+=1.2
arrow(x,CY,x+0.22,CY); x+=0.22
pic('a_eye.png',x,CY-0.37,w=1.25,name='img-eye'); label(x,CY+0.43,1.25,0.25,['눈 주변 6점'],1000); x+=1.25
arrow(x+0.02,CY,x+0.22,CY); x+=0.22
jx=x; box(x,CY-BH/2,1.35,BH,['EAR 계산','깜빡임 판정'],1200,name='box-blink',bold_first=False); x+=1.35
arrow(x,CY,x+0.22,CY); x+=0.22
pic('p_blink.png',x,CY-0.55,w=1.9,name='img-blink'); label(x,CY+0.6,1.9,0.25,['■ 완전   ▲ 불완전'],1000); x+=1.9
arrow(x+0.02,CY,x+0.22,CY); x+=0.22
box(x,CY-BH/2,1.15,BH,['통계 · 알림'],1200,name='box-stats',bold_first=False); x+=1.15
arrow(x,CY,DXL+0.35,CY,'arrow-out')
pic('p_stats.png',DXL+0.4,CY-0.72,w=2.25,name='img-stats'); label(DXL+0.4,CY+0.78,2.25,0.25,['최근 5분 분당 횟수'],1000)
# 보정 입력 (참고 그림의 ROI request)
box(jx-0.35,2.55,2.05,0.5,['시작 3초 보정','평소 EAR = 기준값'],1000,name='box-calib',bold_first=False)
arrow(jx+0.675,3.05,jx+0.675,CY-BH/2,'arrow-calib')
cap=s.shapes.add_textbox(Inches(0.35),Inches(5.75),Inches(12.6),Inches(0.3)); cap.name='figure-caption'
tf=cap.text_frame; tf.word_wrap=True; bp=tf._txBody.find(q('bodyPr'))
for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
runs(tf.paragraphs[0]._p,'**그림 4.** 시스템 구조 (점선 아래로 깊게 감으면 완전, 얕으면 불완전 · 분당 횟수가 기준선 아래면 휴식 알림)',1200)
prs.save(sys.argv[2])
