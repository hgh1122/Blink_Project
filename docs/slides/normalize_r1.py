"""사용자 r1 덱: 4번 슬라이드 글자 규정으로 통일 + 제목·설명 블록 위치 고정 + 7·9번 그림 교체 + 3번 캡션 줄바꿈.
4번 규정: 소제목 줄 = 18pt, 2E5C99, 불릿 없음(marL 341313, indent 0) / 본문 = 16pt, tx1 85%, 레벨 2 불릿."""
import sys, copy
from pptx import Presentation
from pptx.util import Inches, Emu
from lxml import etree
A='http://schemas.openxmlformats.org/drawingml/2006/main'; P='http://schemas.openxmlformats.org/presentationml/2006/main'
def q(t): return f'{{{A}}}{t}'
src,dst=sys.argv[1],sys.argv[2]
prs=Presentation(src)
def set_fill(rPr,kind):
    for f in rPr.findall(q('solidFill')): rPr.remove(f)
    f=etree.Element(q('solidFill'))
    if kind=='head': etree.SubElement(f,q('srgbClr')).set('val','2E5C99')
    else:
        c=etree.SubElement(f,q('schemeClr')); c.set('val','tx1')
        etree.SubElement(c,q('lumMod')).set('val','85000'); etree.SubElement(c,q('lumOff')).set('val','15000')
    # solidFill 은 ln 뒤, latin/ea 앞
    idx=0
    for i,ch in enumerate(rPr):
        if ch.tag==q('ln'): idx=i+1
    rPr.insert(idx,f)
def style_runs(p,kind):
    sz='1800' if kind=='head' else '1600'
    for r in p.findall(q('r'))+p.findall(q('endParaRPr')):
        rPr=r if r.tag==q('endParaRPr') else r.find(q('rPr'))
        if rPr is None: rPr=etree.Element(q('rPr')); r.insert(0,rPr)
        rPr.set('sz',sz); rPr.set('lang',rPr.get('lang','ko-KR'))
        for t in ('latin','ea','cs'):
            for e in rPr.findall(q(t)): rPr.remove(e)
        set_fill(rPr,kind)
    for t in p.iter(q('t')): t.text=t.text.replace('　',' ')
def set_pPr(p,kind,explicit):
    old=p.find(q('pPr'))
    if old is not None: p.remove(old)
    pPr=etree.Element(q('pPr')); p.insert(0,pPr)
    pPr.set('lvl','1')
    if kind=='head':
        pPr.set('marL','341313'); pPr.set('indent','0')
        etree.SubElement(pPr,q('buClrTx')); etree.SubElement(pPr,q('buNone'))
    else:
        if explicit:
            pPr.set('marL','573088'); pPr.set('indent','-231775')
            sb=etree.SubElement(pPr,q('spcBef')); etree.SubElement(sb,q('spcPts')).set('val','300')
        etree.SubElement(pPr,q('buClrTx'))
        if explicit:
            etree.SubElement(pPr,q('buFont')).set('typeface','Noto Sans KR'); etree.SubElement(pPr,q('buChar')).set('char','•')
def kind_of(p,first):
    txt=''.join(t.text for t in p.iter(q('t'))).strip()
    if not txt: return 'empty'
    pPr=p.find(q('pPr'))
    szs={r.get('sz') for r in p.iter(q('rPr'))}
    if first: return 'head'
    if pPr is not None and pPr.find(q('buNone')) is not None: return 'head'
    return 'body'
HEAD_WORDS=('문제점','해결 방안','실제 환경 적용','어려웠던 점','한계','향후 과제')
def normalize(tb,explicit,first_is_head=True):
    seen=False
    for p in tb.findall(q('p')):
        txt=''.join(t.text for t in p.iter(q('t'))).strip()
        k=kind_of(p,first_is_head and not seen)
        if k!='empty' and txt.startswith(HEAD_WORDS) and len(txt)<20: k='head'
        if k=='empty':
            pPr=p.find(q('pPr'))
            continue
        seen=True
        set_pPr(p,k,explicit); style_runs(p,k)
def geo(sh,x,y,w,h=None):
    sh.left,sh.top,sh.width=Inches(x),Inches(y),Inches(w)
    if h is not None: sh.height=Inches(h)
TB_INS=(91440,45720)                               # 자리표시자 기본 여백과 같게
for i,s in enumerate(prs.slides,1):
    if i in (1,2,14): continue
    for sh in s.shapes:
        if sh.name=='Title 1': geo(sh,0.43,0.3,12.35,0.62)
    for sh in list(s.shapes):
        if not sh.has_text_frame: continue
        tb=sh._element.find(f'{{{P}}}txBody')
        if sh.is_placeholder and sh.name.startswith('Content Placeholder'):
            sh.left,sh.top,sh.width=Inches(0.43),Inches(1.07),Inches(12.35)
            if i!=15: normalize(tb,False)
            else: normalize(tb,False)
        elif (i==9 and sh.name=='Content Placeholder 2') or (i==10 and sh.name=='body'):
            bp=tb.find(q('bodyPr'))
            for k,v in zip(('lIns','tIns','rIns','bIns'),(TB_INS[0],TB_INS[1],TB_INS[0],TB_INS[1])): bp.set(k,str(v))
            sh.left,sh.top=Inches(0.43),Inches(1.07)
            if i==10:
                sh.width=Inches(5.2)
                for br in list(tb.iter(q('br'))):          # 강제 줄바꿈 → 공백 (좁은 폭에서 어색하게 끊김)
                    nxt=br.getnext(); prev=br.getprevious()
                    if prev is not None and prev.find(q('t')) is not None: prev.find(q('t')).text=prev.find(q('t')).text.rstrip()+' '
                    br.getparent().remove(br)
            normalize(tb,True)
        elif i==13 and sh.name in ('limits','next'):
            bp=tb.find(q('bodyPr'))
            for k,v in zip(('lIns','tIns','rIns','bIns'),(TB_INS[0],TB_INS[1],TB_INS[0],TB_INS[1])): bp.set(k,str(v))
            sh.left=Inches(0.43 if sh.name=='limits' else 6.9); sh.top=Inches(2.45)
            normalize(tb,True)
# 3번 캡션: 한 줄에 들어가게 폭 넓힘
for sh in prs.slides[2].shapes:
    if sh.name=='figure-caption': sh.left,sh.width=Inches(2.17),Inches(10.4)
# 그림 교체
def swap(slide,name,png):
    sh=[x for x in slide.shapes if x.name==name][0]
    l,t,w,h=sh.left,sh.top,sh.width,sh.height
    pic=slide.shapes.add_picture(png,l,t,w,h); pic.name=name+'_v2'
    sh._element.addprevious(pic._element); sh._element.getparent().remove(sh._element)
F='/home/claude/v4/repo/docs/figures/slides_ko/'
swap(prs.slides[6],'Picture 6',F+'depth_distribution_v2.png')
swap(prs.slides[8],'Picture 3',F+'person_depth_v2.png')
prs.save(dst)
