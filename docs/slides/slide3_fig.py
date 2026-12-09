"""3번: 설명글은 제목 아래 소제목 블록에 한 번에, 그림은 논문식 (a)(b)(c)(d) 패널 + 하단 그림 설명."""
import sys
from pptx import Presentation
from pptx.util import Inches
code=open('concise.py').read().split('T,SUB=')[0].replace('src,dst=sys.argv[1],sys.argv[2]','src=dst=None').replace("prs=Presentation(src); S=prs.slides","")
ns={}; exec(code,ns)
q,etree,runs,P=ns['q'],ns['etree'],ns['runs'],ns['P']
prs=Presentation(sys.argv[1]); s=prs.slides[2]
ns['drop'](s,lambda n:n in('chu2014-figure1','fig-label','circle-photo','photo-credit','source'))

def sub_block(s,l1,bullets):
    ph=[x for x in s.shapes if x.name=='Content Placeholder 2'][0]
    ph.left,ph.top,ph.width,ph.height=Inches(0.43),Inches(1.07),Inches(12.35),Inches(1.75)
    tb=ph._element.find(f'{{{P}}}txBody')
    bp=tb.find(q('bodyPr'))
    for c in list(bp): bp.remove(c)          # normAutofit 제거 → 글자 자동 축소 방지
    for p in tb.findall(q('p')): tb.remove(p)
    p=etree.SubElement(tb,q('p')); pPr=etree.SubElement(p,q('pPr')); pPr.set('marL','341313'); pPr.set('lvl','1'); pPr.set('indent','0')
    etree.SubElement(pPr,q('buClrTx')); etree.SubElement(pPr,q('buNone')); runs(p,l1,1800)
    for b in bullets:
        p=etree.SubElement(tb,q('p')); pPr=etree.SubElement(p,q('pPr')); pPr.set('lvl','1'); etree.SubElement(pPr,q('buClrTx')); runs(p,b,1600)

sub_block(s,'많이 깜빡이는 것보다 **끝까지 감는 것**이 중요',
  ['깜빡임은 눈꺼풀이 눈물막을 펴 주는 동작, 덜 감으면 아래쪽이 덮이지 않음 (a)~(c)',
   '화면을 볼 때 횟수는 종이와 비슷하지만 **불완전 폐안은 더 많음** (d)',
   "'자주'보다 '완전히' 감는 깜빡임이 도움, 눈물막 지표는 횟수보다 불완전 깜빡임과 관련"])

def label(x,y,t):
    tb=s.shapes.add_textbox(Inches(x),Inches(y),Inches(0.4),Inches(0.3)); tb.name='panel-'+t
    tf=tb.text_frame; bp=tf._txBody.find(q('bodyPr'))
    for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
    runs(tf.paragraphs[0]._p,'**'+t+'**',1200)

Y0,PH,GAP=2.95,1.02,0.12
DX=1.55
for i,(f,t) in enumerate([('eye_open.jpg','(a)'),('eye_full.jpg','(b)'),('eye_part.jpg','(c)')]):
    y=Y0+i*(PH+GAP)
    pic=s.shapes.add_picture(f,Inches(1.05+DX),Inches(y),Inches(PH*2.6),Inches(PH)); pic.name='eye'+t
    label(0.62+DX,y,t)
g=[x for x in s.shapes if x.name=='그룹 3'][0]
ns['fit_w'](g,4.55+DX,Y0,0.1); hh=3*PH+2*GAP; g.width=int(Inches(hh)*5.21/3.45); g.height=Inches(hh)
label(4.15+DX,Y0,'(d)')
cap=s.shapes.add_textbox(Inches(0.62+DX),Inches(Y0+hh+0.15),Inches(8.85),Inches(0.5)); cap.name='figure-caption'
tf=cap.text_frame; tf.word_wrap=True; bp=tf._txBody.find(q('bodyPr'))
for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
runs(tf.paragraphs[0]._p,'**그림 1.** (a) 뜬 눈, (b) 완전히 감음, (c) 불완전 폐안 — Talking Face 영상(FGNet) 프레임.  '
     '(d) 화면·종이로 같은 글을 20분 읽을 때 분당 깜빡임과 불완전 폐안 빈도 (Chu 외, 2014)',1200)
ns['caption'](s,0.18,7.2,12.9,'Chu, Rosenfield & Portello (2014). Optom Vis Sci, 91(3), 297-302.  ·  '
  'Portello, Rosenfield & Chu (2013). Optom Vis Sci, 90(5), 482-487.  ·  Jie et al. (2019). The Ocular Surface (PMID 31152804).','source')
prs.save(sys.argv[2])
