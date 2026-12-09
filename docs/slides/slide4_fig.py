"""4번: 설명글은 소제목 블록에 한 번에, 그림 2 (a) 사람별 횟수 범위 (b) 녹화 영상 판독 예시 (c) 전용 장비 LipiView II."""
import sys, os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
code=open('concise.py').read().split('T,SUB=')[0].replace('src,dst=sys.argv[1],sys.argv[2]','src=dst=None').replace("prs=Presentation(src); S=prs.slides","")
ns={}; exec(code,ns)
q,etree,runs,P=ns['q'],ns['etree'],ns['runs'],ns['P']
src,dst=sys.argv[1],sys.argv[2]; lipi=sys.argv[3] if len(sys.argv)>3 else None
prs=Presentation(src); s=prs.slides[3]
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
para('깜빡임 **횟수만으로는 부족**, 완전성 측정은 **전용 장비에 의존**',1800,False)
para('사람마다 분당 깜빡임 횟수 차이가 커서 횟수 하나로는 기준 설정 어려움 (a)',1600,True)
para('기존 연구의 불완전 폐안 측정: 녹화 영상 분석 (b), 전용 간섭계 장비 (c)',1600,True)
para("→ 전용 장비 없이 일반 웹캠으로 **'얼마나 완전히'** 감는지 측정 필요",1600,True)

def label(x,y,t):
    b=s.shapes.add_textbox(Inches(x),Inches(y),Inches(0.4),Inches(0.3)); b.name='panel-'+t
    tf=b.text_frame; bp=tf._txBody.find(q('bodyPr'))
    for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
    runs(tf.paragraphs[0]._p,'**'+t+'**',1200)
Y,H=3.05,2.0
x=1.05
pa=s.shapes.add_picture('fig_a_range.png',Inches(x),Inches(Y),height=Inches(H)); pa.name='fig-a'; label(x-0.42,Y,'(a)')
x+=pa.width/914400+0.6
pb=s.shapes.add_picture('fig_b_frames.jpg',Inches(x),Inches(Y),height=Inches(H)); pb.name='fig-b'; label(x-0.42,Y,'(b)')
x+=pb.width/914400+0.6
CW=2.9
if lipi:
    pc=s.shapes.add_picture(lipi,Inches(x),Inches(Y),height=Inches(H)); pc.name='fig-c'
    if pc.width>Inches(CW):  # 가로로 길면 가운데만
        cut=(1-Inches(CW)/pc.width)/2; pc.crop_left=cut; pc.crop_right=cut; pc.width=Inches(CW)
else:
    pc=s.shapes.add_shape(1,Inches(x),Inches(Y),Inches(CW),Inches(H)); pc.name='fig-c-placeholder'
    pc.fill.solid(); pc.fill.fore_color.rgb=RGBColor(0xEE,0xF1,0xF5); pc.line.color.rgb=RGBColor(0xB0,0xBA,0xC8); pc.line.dash_style=7
    st=pc._element.find(f'{{{P}}}style')
    if st is not None: pc._element.remove(st)
    tf=pc.text_frame; runs(tf.paragraphs[0]._p,'LipiView II 사진 자리',1200); tf.paragraphs[0].alignment=2
label(x-0.42,Y,'(c)')
right=x+CW
cap=s.shapes.add_textbox(Inches(0.63),Inches(Y+H+0.18),Inches(right-0.63),Inches(0.5)); cap.name='figure-caption'
tf=cap.text_frame; tf.word_wrap=True; bp=tf._txBody.find(q('bodyPr'))
for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
runs(tf.paragraphs[0]._p,'**그림 2.** (a) 사람별 분당 깜빡임 범위 (Chu 외, 2014 그림 3 값으로 재작성).  '
     '(b) 녹화 영상 분석 예시: 프레임마다 눈꺼풀 위치 확인 (Talking Face 프레임).  (c) 전용 간섭계 LipiView II (Jie 외, 2019 사용)'
     +('. 사진: Johnson & Johnson Vision' if lipi else ''),1200)
ns['caption'](s,0.18,7.2,12.9,'Chu, Rosenfield & Portello (2014). Optom Vis Sci, 91(3), 297-302.  ·  '
  'Argilés et al. (2015). Invest Ophthalmol Vis Sci, 56(11), 6679-6685.  ·  Jie et al. (2019). The Ocular Surface (PMID 31152804).','source')
prs.save(dst)
