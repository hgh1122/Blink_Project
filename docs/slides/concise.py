"""전체 덱을 사용자 3번 슬라이드 형식으로: 소제목 18/16pt, 본문 16pt, 세부 명사·수치 생략,
논문 그림 제거, 배지·카드·박스 제거, 왼쪽 그림 / 오른쪽 글."""
import sys, re, copy
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from lxml import etree
A='http://schemas.openxmlformats.org/drawingml/2006/main'
P='http://schemas.openxmlformats.org/presentationml/2006/main'
def q(t): return f'{{{A}}}{t}'
src,dst=sys.argv[1],sys.argv[2]
photo=sys.argv[3] if len(sys.argv)>3 else None
prs=Presentation(src); S=prs.slides

def color(rPr):
    f=etree.SubElement(rPr,q('solidFill')); c=etree.SubElement(f,q('schemeClr')); c.set('val','tx1')
    etree.SubElement(c,q('lumMod')).set('val','85000'); etree.SubElement(c,q('lumOff')).set('val','15000')
def runs(p,text,sz):
    for i,part in enumerate(re.split(r'\*\*',text)):
        if not part: continue
        r=etree.SubElement(p,q('r')); rPr=etree.SubElement(r,q('rPr'))
        rPr.set('lang','ko-KR'); rPr.set('altLang','en-US'); rPr.set('sz',str(sz)); rPr.set('b','1' if i%2 else '0')
        color(rPr); etree.SubElement(r,q('t')).text=part

def sub(s,l1,l2):
    ph=[x for x in s.shapes if x.name=='Content Placeholder 2'][0]
    ph.left,ph.top,ph.width,ph.height=Inches(0.43),Inches(1.07),Inches(12.35),Inches(1.0)
    tb=ph._element.find(f'{{{P}}}txBody')
    for p in tb.findall(q('p')): tb.remove(p)
    p=etree.SubElement(tb,q('p')); pPr=etree.SubElement(p,q('pPr')); pPr.set('marL','341313'); pPr.set('lvl','1'); pPr.set('indent','0')
    etree.SubElement(pPr,q('buClrTx')); etree.SubElement(pPr,q('buNone')); runs(p,l1,1800)
    p=etree.SubElement(tb,q('p')); pPr=etree.SubElement(p,q('pPr')); pPr.set('lvl','1'); etree.SubElement(pPr,q('buClrTx')); runs(p,l2,1600)

def keep_only(s,keep):
    for sh in list(s.shapes):
        if sh.name not in keep: sh._element.getparent().remove(sh._element)
def drop(s,pred):
    for sh in list(s.shapes):
        if pred(sh.name): sh._element.getparent().remove(sh._element)

def text(s,x,y,w,h,items,name='body'):
    tb=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)); tb.name=name
    tf=tb.text_frame; tf.word_wrap=True
    bp=tf._txBody.find(q('bodyPr'))
    for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
    txb=tf._txBody
    for p in txb.findall(q('p')): txb.remove(p)
    for i,(k,t) in enumerate(items):
        p=etree.SubElement(txb,q('p')); pPr=etree.SubElement(p,q('pPr'))
        if k=='b': pPr.set('marL','285750'); pPr.set('indent','-285750')
        else: pPr.set('marL','0'); pPr.set('indent','0')
        sb=etree.SubElement(pPr,q('spcBef')); etree.SubElement(sb,q('spcPts')).set('val','0' if i==0 else ('1800' if k=='h' else ('200' if k=='t' else '600')))
        if k=='b':
            etree.SubElement(pPr,q('buFont')).set('typeface','Arial'); etree.SubElement(pPr,q('buChar')).set('char','•')
        else: etree.SubElement(pPr,q('buNone'))
        runs(p,('**'+t+'**') if k=='h' else t,1600)
    return tb

def caption(s,x,y,w,t,name='caption'):
    tb=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(0.25)); tb.name=name
    tf=tb.text_frame; tf.word_wrap=True
    bp=tf._txBody.find(q('bodyPr'))
    for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
    p=tf.paragraphs[0]; p.alignment=2; runs(p._p,t,1000)
def geo(sh,x,y,w,h): sh.left,sh.top,sh.width,sh.height=Inches(x),Inches(y),Inches(w),Inches(h)
def get(s,n): return [x for x in s.shapes if x.name==n]
def fit_w(sh,x,y,w):  # 비율 유지
    r=sh.height/sh.width; geo(sh,x,y,w,w*r)

T,SUB={'Title 1','Content Placeholder 2'},None
RX,RW=6.9,5.9   # 오른쪽 글 영역

# --- 3: 논문 그림 제거, 막대 그룹 확대, 원형 사진
s=S[2]; drop(s,lambda n:n in('chu2014-figure1','fig-label'))
g=get(s,'그룹 3')[0]; fit_w(g,0.75,2.45,6.1)
if photo:
    pic=s.shapes.add_picture(photo,Inches(7.9),Inches(2.25),Inches(3.9),Inches(3.9)); pic.name='circle-photo'
    from PIL import Image
    im=Image.open(photo); iw,ih=im.size
    if iw>ih: c=(1-ih/iw)/2; pic.crop_left=c; pic.crop_right=c
    else: c=(1-iw/ih)/2; pic.crop_top=c*0.6; pic.crop_bottom=c*1.4
    pic.auto_shape_type=9  # MSO_SHAPE.OVAL
    caption(s,7.9,6.25,3.9,'Photo: Laura BC / Burst','photo-credit')

# --- 4
s=S[3]; drop(s,lambda n:n in('chu2014-figure3','fig-label') or n.startswith('flow-'))
sub(s,'깜빡임 횟수만으로는 부족','불완전 폐안 측정은 지금까지 전용 장비에 의존')
text(s,RX,2.45,RW,3.5,[('h','지금까지의 측정'),('b','사람마다 분당 횟수 차이가 큼'),('b','횟수 하나로는 기준 설정 어려움'),
     ('h','필요한 것'),('b','얼마나 완전히 감는지 함께 측정'),('b','전용 장비 없이 일반 웹캠으로 측정')])

# --- 5
s=S[4]; keep_only(s,T)
sub(s,"목표: 횟수와 함께 **'얼마나 완전히'** 감는지 측정",'기존 웹캠 측정은 분당 횟수만 집계')
pic=s.shapes.add_picture('report_top.png',Inches(0.6),Inches(2.6),Inches(5.9)); pic.name='report-fig'
caption(s,0.6,2.6+pic.height/914400+0.1,5.9,'실제 측정 결과 화면 (빨강 = 깜빡임, 주황 = 불완전)')
text(s,RX,2.45,RW,3.8,[('h','차별점'),('b','불완전 깜빡임까지 구분'),('b','사람별 자동 보정'),('b','공개 데이터로 정확도 검증'),('b','시작부터 분석까지 실사용 흐름'),
     ('h','범위'),('b','진단 도구 아님, 측정 · 휴식 권고 도구')])

# --- 6
s=S[5]; drop(s,lambda n:n.startswith(('stage-desc','timing','course')) or n=='line')
sub(s,'시스템 구조','웹캠 한 대로 프레임마다 **5단계** 실시간 처리')
for sh in s.shapes:
    if sh.name.startswith('stage-title'):
        sh.top=Inches(2.25); sh.width=Inches(2.4); sh.left=sh.left-Inches(0.1)
        for r in sh._element.iter(q('rPr')): r.set('sz','1600')
text(s,0.6,4.45,12.2,2.0,[('h','수업 내용과의 연결'),('b','10장 동적 비전: 얼굴 랜드마크를 깜빡임 판정으로 확장'),
     ('b','8장 CNN: 눈 열림/닫힘 CNN 학습 및 규칙 방식과 비교'),('b','6장 비전 에이전트: 상태 머신으로 감지 흐름 판정')])

# --- 7
s=S[6]; keep_only(s,T|{'Picture 3','Picture 6','TextBox 26'})
sub(s,'핵심 알고리즘','평소 대비 EAR 감소 비율로 **완전 / 불완전** 구분')
for sh in s.shapes:
    if sh.name=='TextBox 26':
        sh.top=Inches(6.6)
        for r in sh._element.iter(q('rPr')): r.set('sz','1000')
text(s,RX,2.45,RW,3.8,[('h','판정 규칙'),('b','눈 개방도(EAR) = 세로 거리 ÷ 가로 거리'),('b','깊이 = 깜빡임 중 최소 EAR ÷ 평소 EAR'),
     ('b','깊이 35% 미만 완전, 이상 불완전'),('b','평소 EAR은 시작 직후 사람별 측정')])

# --- 8
s=S[7]; keep_only(s,T|{'Picture 3','TextBox 8'})
sub(s,'어려웠던 점 ① 연속 깜빡임','다시 뜨다 감는 지점에서 **분할**')
for r in get(s,'TextBox 8')[0]._element.iter(q('rPr')): r.set('sz','1000')
text(s,RX+0.3,2.45,RW-0.3,3.8,[('h','문제'),('b','빠른 연속 깜빡임을 한 번의 긴 감음으로 인식'),('b','길이 제한에 걸려 모두 누락'),
     ('h','해결'),('b','감은 상태에서 다시 뜨다 감는 지점을 찾아 분할'),('b','연속 깜빡임도 각각 집계')])

# --- 9
s=S[8]; keep_only(s,T|{'Picture 3'})
sub(s,"어려웠던 점 ② 사람마다 다른 '완전히 감음'",'평소 값으로 나눈 **비율로 정규화**')
pic=get(s,'Picture 3')[0]; fit_w(pic,0.6,2.7,6.0)
caption(s,0.6,2.7+pic.height/914400+0.1,6.0,'GRID corpus (CC BY 4.0) · 파랑 = 완전, 주황 = 불완전')
text(s,RX,2.45,RW,3.8,[('h','문제'),('b',"같은 '완전히 감음'도 사람마다 깊이가 다름"),('h','시도'),('b','사람별 자동 기준 → 새 사람에서 오히려 정확도 하락'),
     ('h','결정'),('b','평소 EAR로 나눈 비율 + 고정 기준'),('b','여러 사람 데이터로 기준 선정 · 검증')])

# --- 10
s=S[9]; keep_only(s,T|{'Picture 3'})
sub(s,'어려웠던 점 ③ 실제 사용 환경','자리 비움 · 느린 카메라에도 **수치 유지**')
pic=get(s,'Picture 3')[0]; geo(pic,1.2,2.3,3.43,3.85)
caption(s,0.6,6.25,4.6,'시뮬레이션 화면 (Talking Face)')
text(s,5.8,2.45,7.0,3.8,[('h','실제 사용 환경 대응'),('b','얼굴 위치 가이드: 타원에 맞추면 흰색 → 초록'),('b','얼굴을 놓치면 일시정지, 멈춘 시간은 통계에서 제외'),
     ('b','카메라 읽기를 별도 스레드로 분리해 속도 향상'),('b','실제 처리 속도 기준으로 깜빡임 길이 계산')])

# --- 11
s=S[10]; drop(s,lambda n:n.startswith(('dataset-sizes','improve')))
sub(s,'성능 검증','처음 보는 공개 데이터 3종에서 높은 검출 성능')
for r in get(s,'source')[0]._element.iter(q('rPr')): r.set('sz','1000')
text(s,8.2,2.45,4.6,3.6,[('h','개선 과정'),('b','v2 기준 완화: 놓친 깜빡임 감소'),('b','v3 닫힘 속도 필터: 시선 이동 오검출 감소'),('b','v4 연속 깜빡임 분할: 연속 깜빡임 검출')])

# --- 12
s=S[11]; drop(s,lambda n:n.startswith(('badge','cmp-note')))
sub(s,'최신 모델 · CNN과 비교','가벼운 규칙 방식이 딥러닝 모델과 **같은 수준**')
for r in get(s,'source')[0]._element.iter(q('rPr')): r.set('sz','1000')
get(s,'source')[0].top=Inches(6.6)
text(s,0.6,5.15,12.2,1.4,[('b','정확도: 깜빡임 전용 딥러닝 모델과 같은 수준'),('b','속도: 딥러닝은 프레임당 추가 계산이 큼'),('b','결론: 실시간에는 규칙 방식, CNN은 비교 · 보조 신호로 활용')])

# --- 13
s=S[12]; keep_only(s,T|{'Picture 3'})
sub(s,'시연','시작 → 얼굴 가이드 → 감지 → 종료 시 **분석 화면**')
text(s,6.2,2.2,6.6,4.3,[('h','시연 순서'),('b','감지 시작 → 얼굴 가이드 맞추기'),('b','보통 깜빡임 · 반만 감기'),('b','자리 비우기 → 일시정지, 복귀 시 재개'),('b','감지 종료 → 분석 화면'),
     ('h','화면 구성'),('b','상단: 휴식 알림'),('b','그래프: 깜빡임 · 불완전 표시'),('b','하단: 분당 횟수 · 불완전 비율')])

# --- 14
s=S[13]; keep_only(s,T)
sub(s,'한계와 향후 과제','측정 도구로서의 **범위 명확화**')
text(s,0.6,2.45,5.9,3.5,[('h','한계'),('b','진단 도구가 아님'),('b','판정 기준이 논문 측정 방식과 다름'),('b','검증 데이터가 적음')],'limits')
text(s,RX,2.45,RW,3.5,[('h','향후 과제'),('b','증상 설문과 함께 장기간 측정'),('b','전용 장비 측정값과 비교'),('b','더 많은 사람 · 고속 카메라로 재검증')],'next')

prs.save(dst)
