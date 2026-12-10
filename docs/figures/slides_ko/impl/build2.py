import json, copy, sys
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree
from PIL import Image

SRC='/mnt/user-data/outputs/blink_monitor_presentation_r2.pptx'
OUT='/mnt/user-data/outputs/blink_monitor_presentation_r4.pptx'
D=str(__import__('pathlib').Path(__file__).parent)+'/'
prs=Presentation(SRC)
A='http://schemas.openxmlformats.org/drawingml/2006/main'
STAGES=['얼굴 랜드마크','EAR 계산','깜빡임 판정','통계 · 화면 표시']
MC=[RGBColor(0x4A,0x90,0xD9),RGBColor(0xE0,0x7B,0x00),RGBColor(0xC0,0x39,0x2B),RGBColor(0x2E,0x8B,0x57)]
NAVY=RGBColor(0x15,0x24,0x37)

def body_color(rPr, grey=False):
    sf=etree.SubElement(rPr,qn('a:solidFill')); sc=etree.SubElement(sf,qn('a:schemeClr'),val='tx1')
    etree.SubElement(sc,qn('a:lumMod'),val='50000' if grey else '85000')
    etree.SubElement(sc,qn('a:lumOff'),val='50000' if grey else '15000')

def para(txBody, kind, runs):
    p=etree.SubElement(txBody,qn('a:p'))
    if kind=='head':
        pPr=etree.SubElement(p,qn('a:pPr'),lvl='1',marL='341313',indent='0')
        etree.SubElement(pPr,qn('a:buClrTx')); etree.SubElement(pPr,qn('a:buNone'))
    else:
        pPr=etree.SubElement(p,qn('a:pPr'),lvl='1'); etree.SubElement(pPr,qn('a:buClrTx'))
    for text,style in runs:
        r=etree.SubElement(p,qn('a:r'))
        rPr=etree.SubElement(r,qn('a:rPr'),lang='ko-KR',altLang='en-US',sz='1800' if kind=='head' else '1600',b='1' if style=='cur' else '0',dirty='0')
        if kind=='head' or style=='cur':
            sf=etree.SubElement(rPr,qn('a:solidFill')); etree.SubElement(sf,qn('a:srgbClr'),val='2E5C99')
        else: body_color(rPr, grey=(style=='grey'))
        etree.SubElement(r,qn('a:t')).text=text

def set_alpha(shape, a):
    sc=shape.fill._xPr.find(qn('a:solidFill')).find(qn('a:srgbClr'))
    etree.SubElement(sc,qn('a:alpha'),val=str(int(a*1000)))

def box(sl,x,y,w,h,fill=None,line=None,lw=None,shape=MSO_SHAPE.RECTANGLE,name=None):
    s=sl.shapes.add_shape(shape,Inches(x),Inches(y),Inches(w),Inches(h))
    if fill is None: s.fill.background()
    else: s.fill.solid(); s.fill.fore_color.rgb=fill
    if line is None: s.line.fill.background()
    else: s.line.color.rgb=line; s.line.width=Pt(lw or 1)
    s.shadow.inherit=False
    if name: s.name=name
    return s

def text(sl,x,y,w,h,t,sz,color,bold=False,align=PP_ALIGN.LEFT,font='Noto Sans KR',name=None,anchor=MSO_ANCHOR.TOP,mono=False):
    tb=sl.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)); tf=tb.text_frame
    tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0; tf.word_wrap=False; tf.vertical_anchor=anchor
    from pptx.enum.text import MSO_AUTO_SIZE; tf.auto_size=MSO_AUTO_SIZE.NONE
    if name: tb.name=name
    tf.paragraphs[0].alignment=align
    return tb, tf

def run(p,t,sz,color,bold=False,font='Noto Sans KR'):
    r=p.add_run(); r.text=t; f=r.font; f.size=Pt(sz); f.bold=bold; f.color.rgb=color; f.name=font
    rPr=r._r.get_or_add_rPr(); ea=rPr.find(qn('a:ea'))
    if ea is None: ea=etree.SubElement(rPr,qn('a:ea'))
    ea.set('typeface','Noto Sans KR')
    return r

def badge(sl,cx,cy,n,color):
    s=box(sl,cx-0.12,cy-0.12,0.24,0.24,fill=color,line=RGBColor(255,255,255),lw=1,shape=MSO_SHAPE.OVAL,name=f'badge-{n}')
    tf=s.text_frame; tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
    tf.vertical_anchor=MSO_ANCHOR.MIDDLE; p=tf.paragraphs[0]; p.alignment=PP_ALIGN.CENTER
    run(p,str(n),10,RGBColor(255,255,255),True,'Noto Sans KR')
    return s

def build(spec, layout, after_idx):
    sl=prs.slides.add_slide(layout)
    # 위치 이동
    lst=prs.slides._sldIdLst; el=lst[-1]; lst.remove(el); lst.insert(after_idx, el)
    ph={p.placeholder_format.idx:p for p in sl.placeholders}
    t=ph[0]; t.left,t.top,t.width,t.height=Inches(0.43),Inches(0.3),Inches(12.35),Inches(0.62)
    tb=t.text_frame._txBody
    for p in tb.findall(qn('a:p')): tb.remove(p)
    p=etree.SubElement(tb,qn('a:p')); r=etree.SubElement(p,qn('a:r'))
    rPr=etree.SubElement(r,qn('a:rPr'),lang='en-US',altLang='ko-KR',b='1',dirty='0')
    etree.SubElement(rPr,qn('a:latin'),typeface='Noto Sans KR'); etree.SubElement(rPr,qn('a:ea'),typeface='Noto Sans KR')
    etree.SubElement(r,qn('a:t')).text=spec['title']
    c=ph[1]; c.left,c.top,c.width,c.height=Inches(0.43),Inches(1.07),Inches(12.35),Inches(1.0)
    tb=c.text_frame._txBody
    for p in tb.findall(qn('a:p')): tb.remove(p)
    para(tb,'head',[('처리 흐름',None)])
    runs=[]
    for i,s in enumerate(STAGES):
        if i: runs.append(('  →  ','grey'))
        runs.append((s,'cur' if s in spec['cur'] else 'grey'))
    para(tb,'body',runs)
    para(tb,'body',[(spec['summary'],None)])

    # 그림
    ix,iy,iw=spec['img_xywh']; W,H=Image.open(spec['img']).size; ih=iw*H/W
    pic=sl.shapes.add_picture(spec['img'],Inches(ix),Inches(iy),Inches(iw),Inches(ih)); pic.name='figure'
    pic.line.color.rgb=RGBColor(0xBF,0xBF,0xBF); pic.line.width=Pt(0.75)
    cy=iy+ih+0.08
    _,tf=text(sl,0.43,cy,5.6,0.28,'',12,None,name='figure-caption') if spec.get('caption') else (None,None)
    if tf is not None:
      tf.paragraphs[0].alignment=PP_ALIGN.CENTER; run(tf.paragraphs[0],spec['caption'],12,RGBColor(0x40,0x40,0x40))
    # 번호 설명
    if spec.get('table'): spec['table'](sl,cy)
    for k,line in enumerate(spec.get('points',[])):
        if k==0:
            _,tf=text(sl,0.55,cy+0.36,5.6,0.9,'',12,None,name='points'); tf.word_wrap=True
        p=tf.paragraphs[0] if k==0 else tf.add_paragraph(); p.space_after=Pt(4)
        run(p,f'{k+1}  ',13,MC[k],True); run(p,line,13,RGBColor(0x26,0x26,0x26))

    # 코드 패널
    PX,PY,PW=spec.get('panel',(6.25,2.2,6.65)); LH=spec.get('lh',0.205)
    lines=spec['code']; PH=0.48+LH*len(lines)+0.15
    box(sl,PX,PY,PW,PH,fill=NAVY,name='code-panel')
    _,tf=text(sl,PX+0.38,PY+0.12,PW-0.5,0.22,'',9,None,name='code-file')
    run(tf.paragraphs[0],spec['file'],10,RGBColor(0x9F,0xB3,0xCC),False,'Consolas')
    y0=PY+0.48
    for k,(a,b) in enumerate(spec['hl']):          # 강조 (줄 번호 a~b, 0부터)
        hy=y0+LH*a-0.01; hh=LH*(b-a+1)+0.02
        h=box(sl,PX+0.3,hy,PW-0.38,hh,fill=MC[k],name=f'code-highlight-{k+1}'); set_alpha(h,22)
        box(sl,PX+0.3,hy,0.04,hh,fill=MC[k],name=f'code-highlight-{k+1}-bar')
    for k,ln in enumerate(lines):
        _,tf=text(sl,PX+0.47,y0+LH*k,PW-0.5,LH,'',10,None,name=f'code-{k+1}',anchor=MSO_ANCHOR.MIDDLE)
        p=tf.paragraphs[0]
        if '#' in ln and not ln.lstrip().startswith('"'):
            i=ln.index('#'); code,com=ln[:i],ln[i:]
        else: code,com=ln,''
        if ln.lstrip().startswith('#'):
            run(p,ln,spec.get('csz',10),RGBColor(0x7F,0x95,0xB0),False,'Consolas')
        else:
            if code: run(p,code,spec.get('csz',10),RGBColor(0xE6,0xEC,0xF4),False,'Consolas')
            if com: run(p,com,spec.get('csz',10),RGBColor(0x8F,0xA8,0xC8),False,'Consolas')
    # 꺾은선 + 번호
    for k,(a,b) in enumerate(spec['hl']):
        hy=y0+LH*a+LH*(b-a+1)/2
        tg=spec['targets'][k]
        if tg[0]=='abs': X0,Y0,X1,Y1=tg[1:]          # 슬라이드 절대 좌표 (표의 줄)
        else:
            tx0,ty0,tx1,ty1=tg                        # 그림 안 비율 좌표
            X0,Y0,X1,Y1=ix+tx0*iw,iy+ty0*ih,ix+tx1*iw,iy+ty1*ih
        box(sl,X0,Y0,X1-X0,Y1-Y0,line=MC[k],lw=2.25 if tg[0]=='abs' else 1.75,name=f'figure-target-{k+1}')
        ex,ey=X1,(Y0+Y1)/2
        bx=PX+0.3
        gx=5.82+0.11*k
        route=spec.get('route','side')
        if route=='side':
            pts=[(bx,hy),(gx,hy),(gx,ey),(ex,ey)]
        else:                                     # 그림 위쪽으로 돌아 대상 위로 내려감
            tx=(X0+X1)/2; ry=iy-0.08-0.07*k
            pts=[(bx,hy),(gx,hy),(gx,ry),(tx,ry),(tx,Y0)]
        ff=sl.shapes.build_freeform(Inches(pts[0][0]),Inches(pts[0][1]),scale=1.0)
        ff.add_line_segments([(Inches(x),Inches(y)) for x,y in pts[1:]],close=False)
        cn=ff.convert_to_shape(); cn.fill.background(); cn.shadow.inherit=False
        cn.name=f'link-{k+1}'; cn.line.color.rgb=MC[k]; cn.line.width=Pt(1.5)
        ln=cn.line._get_or_add_ln(); etree.SubElement(ln,qn('a:tailEnd'),type='oval',w='sm',len='sm')
        badge(sl,PX+0.15,hy,k+1,MC[k])
        bxy=spec.get('badge_at',{}).get(k,'tl')
        bpos={'tl':(X0,Y0),'tr':(X1,Y0),'br':(X1,Y1),'bl':(X0,Y1),'l':(X0,(Y0+Y1)/2),'r':(X1+0.16,(Y0+Y1)/2)}[bxy]
        badge(sl,*bpos,k+1,MC[k])
    return sl


# ---------- 값 추적 표 ----------
TX,TW=0.5,5.25
ROWS=[('n','ear','state','min_ear','판정'),
      ('3191','0.267','OPEN','–','닫힘 기준 위'),
      ('3192','0.061','OPEN → CLOSED','0.061','① < 0.229 → 닫힘 시작'),
      ('3193','0.045','CLOSED','0.045','② 최솟값 갱신'),
      ('3194~97','0.075~0.222','CLOSED','0.045','아직 0.244 아래'),
      ('3198','0.266','CLOSED → OPEN','0.045','③ > 0.244 → 1회 확정'),
      ('_finish','ratio = 0.045 / 0.305 = 0.15','','','④ < 0.35 → 완전')]
RH=0.26; TROW={}
def cell_border(c, color='000000', w=12700):
    tcPr=c._tc.get_or_add_tcPr()
    for tag in ('a:lnL','a:lnR','a:lnT','a:lnB'):
        old=tcPr.find(qn(tag))
        if old is not None: tcPr.remove(old)
        ln=etree.SubElement(tcPr,qn(tag),w=str(w),cap='flat',cmpd='sng',algn='ctr')
        sf=etree.SubElement(ln,qn('a:solidFill')); etree.SubElement(sf,qn('a:srgbClr'),val=color)
        etree.SubElement(ln,qn('a:prstDash'),val='solid')
    # 테두리는 채우기보다 앞에 와야 함 (스키마 순서)
    fill=[e for e in tcPr if e.tag in (qn('a:solidFill'),qn('a:noFill'))]
    for e in fill: tcPr.remove(e); tcPr.append(e)

def trace_table(sl,cy):
    ty=cy+0.36
    gt=sl.shapes.add_table(len(ROWS),5,Inches(TX),Inches(ty),Inches(TW),Inches(RH*len(ROWS))); gt.name='trace-table'
    t=gt.table
    tblPr=t._tbl.tblPr; sid=tblPr.find(qn('a:tableStyleId'))
    if sid is not None: tblPr.remove(sid)
    for a in ('firstRow','bandRow'): tblPr.set(a,'0')
    for j,w in enumerate((0.74,0.9,1.34,0.66,1.61)): t.columns[j].width=Inches(w)
    last=len(ROWS)-1
    for i,row in enumerate(ROWS):
        t.rows[i].height=Inches(RH)
        for j,v in enumerate(row):
            c=t.cell(i,j); c.margin_left=c.margin_right=Inches(0.06); c.margin_top=c.margin_bottom=0
            c.vertical_anchor=MSO_ANCHOR.MIDDLE
            c.fill.solid(); c.fill.fore_color.rgb=RGBColor(0xE6,0xE6,0xE6) if i==0 else RGBColor(255,255,255)
            cell_border(c)
            p=c.text_frame.paragraphs[0]
            p.alignment=PP_ALIGN.CENTER if i==0 or j in (1,2,3) and not (i==last and j==1) else PP_ALIGN.LEFT
            if v:
                r=run(p,v,10,RGBColor(0,0,0),bold=(i in (0,last)),font='Times New Roman')
                r._r.get_or_add_rPr().find(qn('a:ea')).set('typeface','바탕')
    t.cell(last,1).merge(t.cell(last,3))
    for i in range(len(ROWS)): TROW[i]=(TX,ty+RH*i,TX+TW,ty+RH*(i+1))
    # 코드 번호별 색 테두리 (④ 는 build 에서 연결선 대상 상자로 그림)
    for i,k in ((2,0),(3,1),(5,2)):
        x0,y0,x1,y1=TROW[i]
        box(sl,x0,y0,x1-x0,y1-y0,line=MC[k],lw=2.25,name=f'trace-row-{k+1}')

z=json.load(open(D+'zoom.json'))
def fr(x0,y0,x1,y1): return [x0/720,(y0-230)/578,x1/720,(y1-230)/578]
A=dict(title='Implementation ① EAR & Statistics',cur=['EAR 계산','통계 · 화면 표시'],
 summary='눈 6점으로 EAR을 계산하고 판정 결과를 최근 60초 통계로 화면에 표시',
 img=D+'i3.png',img_xywh=(0.95,2.25,4.3),caption='감지 중 화면: 영상 · EAR 그래프 · 통계',
 points=['세로 거리 2개 평균 ÷ 가로 거리 = EAR','매 프레임 EAR을 최근 10초 그래프에 추가','최근 60초 기준 분당 깜빡임 · 불완전 비율'],
 file='openness.py · ear()  /  main.py · 메인 루프   (핵심 줄 발췌)',
 code=['# openness.py · 눈 6점 → EAR',
       'v1 = np.linalg.norm(p2 - p6)    # 세로 거리 1',
       'v2 = np.linalg.norm(p3 - p5)    # 세로 거리 2',
       'h = np.linalg.norm(p1 - p4)     # 가로 거리',
       'return float((v1 + v2) / (2.0 * h))',
       '',
       '# main.py · 프레임마다',
       'r, l, avg = openness(out)       # 두 눈 평균',
       'ev = bd.update(k, avg)          # 깜빡임 판정 → 다음 장',
       'if ev is not None:',
       '    stats.add(t_act, ev["ratio"], ev["incomplete"])',
       'dash.push(avg, bd.base, ev)     # 그래프에 추가',
       'rate = stats.per_minute(t_act)  # 분당 횟수',
       'inc = stats.incomplete_ratio(t_act)'],
 hl=[(1,4),(11,11),(12,13)], csz=12, lh=0.26,
 targets=[fr(236,282,396,322),fr(6,603,446,750),fr(456,606,632,667)], badge_at={1:'tl',2:'r'})
B=dict(title='Implementation ② Blink State Machine',cur=['깜빡임 판정'],
 summary='실제 영상의 깜빡임 한 번을 프레임 단위로 따라간 변수 값',
 img=D+'zoom.png',img_xywh=(0.5,2.25,5.0),caption='깜빡임 1회 동안의 EAR과 두 기준선',
 table=trace_table,
 file='blink.py · BlinkDetector.update() / _finish()   (핵심 줄 발췌)',
 code=['self.base = float(np.median(self.buf))  # 최근 10초 중앙값',
       'close_th = self.base * self.k_close     # × 0.75',
       'open_th = self.base * self.k_open       # × 0.80',
       '',
       'if self.state == "OPEN":',
       '    if ear < close_th:',
       '        self.state = "CLOSED"',
       '        self.min_ear = ear',
       'elif self.state == "CLOSED":',
       '    if ear < self.min_ear:',
       '        self.min_ear = ear',
       '    if ear > open_th:',
       '        self.state = "OPEN"',
       '        return self._finish(n - 1)',
       '# _finish() · 깜빡임 1회 확정',
       'ratio = self.min_ear / self.base',
       'incomplete = ratio >= self.k_incomplete  # 0.35'],
 hl=[(4,7),(9,10),(11,13),(15,16)], csz=12, lh=0.245,
 targets=[z['c'],z['m'],z['o'],None], badge_at={0:'tl',1:'bl',2:'tr'})

lay=prs.slides[6].slide_layout
build(A,lay,7)
# B: 표 줄 좌표가 표를 만든 뒤에 정해지므로 표를 먼저 계산
_W,_H=Image.open(B['img']).size; _cy=2.25+5.0*_H/_W+0.08
for i in range(len(ROWS)): TROW[i]=(TX,_cy+0.36+RH*i,TX+TW,_cy+0.36+RH*(i+1))
B['targets'][3]=('abs',*TROW[6]); B['badge_at'][3]='r'
build(B,lay,8)
prs.save(OUT); print('saved')
