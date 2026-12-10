from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from lxml import etree
import copy
SRC='/mnt/user-data/outputs/blink_monitor_presentation_r4.pptx'; OUT='/mnt/user-data/outputs/blink_monitor_presentation_r5.pptx'
prs=Presentation(SRC); S=lambda n: prs.slides[n-1]
def shape(n,name):
    return [s for s in S(n).shapes if s.name==name][0]
def set_par(p,text):
    rs=p.runs
    rs[0].text=text
    for r in rs[1:]: r._r.getparent().remove(r._r)

# 1) 제목 번호
TT={5:'02. Goal & Contribution',6:'03. System Architecture',7:'03. Core Algorithm: EAR Depth',
    8:'03. Implementation ① EAR & Statistics',9:'03. Implementation ② Blink State Machine',
    10:'04. Challenge ① Blink Bursts',11:'04. Challenge ② Per-person Closure',12:'04. Challenge ③ Real-world Use',
    13:'05. Comparison with CNN & SOTA',14:'06. Demo',15:'06. Limitations & Future Work'}
for n,t in TT.items():
    set_par(S(n).shapes.title.text_frame.paragraphs[0],t)

# 2) 글자 실수
ps=[p for p in S(4).placeholders if p.placeholder_format.idx==1][0].text_frame.paragraphs
txt=[p.text for p in ps]; print(txt)
set_par(ps[1],'사람마다 분당 횟수 차이가 커서 횟수만으로 판단하기 어려움')
set_par(ps[3],'기존 측정은 전용 장비 필요')
set_par(ps[4],'불완전 폐안 측정은 지금까지 전용 장비에 의존')
set_par(ps[5],'본 프로젝트는 일반 웹캠으로 불완전 깜빡임을 측정')
ps=shape(12,'body').text_frame.paragraphs
print([p.text for p in ps])
set_par(ps[1],'자리 비움이나 큰 얼굴 회전 시 인식에서 벗어남')
set_par(ps[2],'인식을 벗어난 동안에도 계속 평가해 불완전 깜빡임 비율이 부정확')

# 3) 그림 번호 캡션
cap_src=shape(3,'figure-caption')._element
def caption(n,num,text,x,y,w,label='그림'):
    el=copy.deepcopy(cap_src); S(n).shapes._spTree.append(el)
    sh=S(n).shapes[-1]; sh.name='figure-caption'
    sh.left,sh.top,sh.width=Inches(x),Inches(y),Inches(w)
    p=sh.text_frame.paragraphs[0]; rs=p.runs
    rs[0].text=f'{label} {num}.'; rs[1].text=' '+text
    for r in rs[2:]: r._r.getparent().remove(r._r)
    p.alignment=PP_ALIGN.CENTER
def move(n,name,dy=0,scale=None,cx=None):
    sh=shape(n,name)
    if scale:
        w,h=sh.width*scale,sh.height*scale
        if cx is not None: sh.left=int(Inches(cx)-w/2)
        sh.width,sh.height=int(w),int(h)
    sh.top=int(sh.top+Inches(dy))
    return sh
def existing(n,num,text):
    sh=[s for s in S(n).shapes if s.name=='figure-caption'][0]
    p=sh.text_frame.paragraphs[0]
    if len(p.runs)>=2 and p.runs[0].text.startswith('그림'):
        p.runs[0].text=f'그림 {num}.'
    else:   # 빌드 스크립트 캡션: 앞에 굵은 번호 run 추가
        r0=p.runs[0]._r; nr=copy.deepcopy(r0); r0.addprevious(nr)
        p.runs[0].text=f'그림 {num}. '; p.runs[0].font.bold=True

caption(4,2,'전용 측정 장비와 웹캠 사용 환경',7.3,6.1,5.8)
move(6,'그림 22',scale=5.0/5.3,cx=13.333/2); caption(6,4,'시스템 구조',0.43,6.88,12.45)
for nm in ('그룹 11','그림 10','Picture 6_v2'): move(7,nm,dy=-0.45)
caption(7,5,'EAR 계산과 깊이 분포',0.43,6.87,12.45)
existing(8,6,None); existing(9,7,None)
caption(9,1,'깜빡임 1회 동안의 변수 값',0.43,6.78,5.6,label='표')
move(10,'그림 5',scale=0.92); caption(10,8,'연속 깜빡임 분할 전후',0.43,6.75,5.9)
caption(11,9,'사람별 깊이와 두 기준 비교',0.43,6.66,12.45)
caption(12,10,'얼굴 가이드와 얼굴 놓침 일시정지',5.65,6.5,7.3)
move(13,'그림 14',scale=4.75/5.0,cx=13.333/2); caption(13,11,'CNN 구성과 판정 비교',0.43,6.78,12.45)
caption(14,12,'시연 화면',0.43,6.78,12.45)
prs.save(OUT); print('saved')
p2=Presentation(OUT); s=p2.slides[9]
for sh in s.shapes:
    if sh.name=='TextBox 8': sh.left,sh.top=Inches(0.18),Inches(7.2)
p2.save(OUT); print('moved source')
