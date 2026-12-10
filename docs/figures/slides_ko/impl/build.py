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
OUT='/mnt/user-data/outputs/blink_monitor_presentation_r3.pptx'
D=str(__import__('pathlib').Path(__file__).parent)+'/'
prs=Presentation(SRC)
A='http://schemas.openxmlformats.org/drawingml/2006/main'
STAGES=['얼굴 랜드마크','EAR 계산','깜빡임 판정','통계 · 화면 표시']
MC=[RGBColor(0x4A,0x90,0xD9),RGBColor(0xE0,0x7B,0x00),RGBColor(0xC0,0x39,0x2B)]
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
    _,tf=text(sl,0.43,cy,5.6,0.28,'',12,None,name='figure-caption'); tf.paragraphs[0].alignment=PP_ALIGN.CENTER
    run(tf.paragraphs[0],spec['caption'],12,RGBColor(0x40,0x40,0x40))
    # 번호 설명
    _,tf=text(sl,0.55,cy+0.36,5.6,0.9,'',12,None,name='points'); tf.word_wrap=True
    for k,line in enumerate(spec['points']):
        p=tf.paragraphs[0] if k==0 else tf.add_paragraph(); p.space_after=Pt(4)
        run(p,f'{k+1}  ',13,MC[k],True); run(p,line,13,RGBColor(0x26,0x26,0x26))

    # 코드 패널
    PX,PY,PW=6.25,2.2,6.65; LH=spec.get('lh',0.205)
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
            run(p,ln,10,RGBColor(0x7F,0x95,0xB0),False,'Consolas')
        else:
            if code: run(p,code,10,RGBColor(0xE6,0xEC,0xF4),False,'Consolas')
            if com: run(p,com,10,RGBColor(0x8F,0xA8,0xC8),False,'Consolas')
    # 꺾은선 + 번호
    for k,(a,b) in enumerate(spec['hl']):
        hy=y0+LH*a+LH*(b-a+1)/2
        tx0,ty0,tx1,ty1=spec['targets'][k]        # 그림 안 비율 좌표
        X0,Y0,X1,Y1=ix+tx0*iw,iy+ty0*ih,ix+tx1*iw,iy+ty1*ih
        box(sl,X0,Y0,X1-X0,Y1-Y0,line=MC[k],lw=1.75,name=f'figure-target-{k+1}')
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

i1=json.load(open(D+'i1.json')); i2=json.load(open(D+'i2.json'))
S1=dict(title='Implementation ① Face Landmarks & EAR',cur=['얼굴 랜드마크','EAR 계산'],
 summary='MediaPipe 얼굴 478점 중 눈 주변 6점으로 프레임마다 눈 개방도 계산',
 img=D+'i1.png',img_xywh=(1.45,2.25,3.05),caption='프레임마다 검출한 얼굴 점과 눈 6점',
 points=['눈 6점 번호: 눈꼬리 2 · 위 눈꺼풀 2 · 아래 눈꺼풀 2','프레임마다 478점 검출 → 0~1 좌표를 픽셀로 변환','세로 거리 2개 평균 ÷ 가로 거리 = EAR'],
 file='face_eye.py · detect()  /  openness.py · ear()',
 code=['# face_eye.py · 눈 6점 번호 (p1 ~ p6)',
       'RIGHT_EYE = [33, 160, 158, 133, 153, 144]',
       'LEFT_EYE  = [362, 385, 387, 263, 373, 380]',
       '',
       'def detect(self, frame_bgr, timestamp_ms):',
       '    h, w = frame_bgr.shape[:2]',
       '    rgb = cv.cvtColor(frame_bgr, cv.COLOR_BGR2RGB)',
       '    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)',
       '    result = self.landmarker.detect_for_video(image, timestamp_ms)',
       '    if not result.face_landmarks:            # 얼굴 없음',
       '        return None',
       '    lms = result.face_landmarks[0]           # 478점',
       '    pts = np.array([[p.x * w, p.y * h] for p in lms], dtype=np.float32)',
       '    return {"right": pts[RIGHT_EYE], "left": pts[LEFT_EYE], ...}',
       '',
       '# openness.py · EAR',
       'def ear(eye):',
       '    p1, p2, p3, p4, p5, p6 = eye',
       '    v1 = np.linalg.norm(p2 - p6)      # 세로 거리 1',
       '    v2 = np.linalg.norm(p3 - p5)      # 세로 거리 2',
       '    h = np.linalg.norm(p1 - p4)       # 가로 거리',
       '    return float((v1 + v2) / (2.0 * h))   # (0 나누기 방지 생략)'],
 hl=[(1,2),(8,12),(18,21)],
 targets=[i1['eyes'],i1['face'],i1['ear']], badge_at={}, lh=0.185)
S2=dict(title='Implementation ② Blink State Machine',cur=['깜빡임 판정'],
 summary='평소 EAR 대비 비율로 닫힘 · 열림을 판정하고 최소 EAR로 완전 / 불완전 구분',
 img=D+'i2.png',img_xywh=(0.55,2.45,4.85),caption='같은 영상 약 11초 동안의 EAR_new와 판정 결과',
 points=['평소의 75% 아래로 내려가면 닫힘 시작','다시 열림 기준 위로 올라오면 깜빡임 1회 확정','깊이 = 최소 EAR ÷ 평소 EAR, 0.35 이상이면 불완전'],
 file='blink.py · BlinkDetector.update() / _finish()',
 code=['self.base = float(np.median(self.buf))   # 최근 10초 중앙값',
       'close_th = self.base * self.k_close      # 0.75',
       'open_th = self.base * self.k_open        # 0.80 (main.py)',
       '',
       'if self.state == "OPEN":',
       '    if ear < close_th:                   # 닫힘 시작',
       '        self.state = "CLOSED"',
       '        self.start = n',
       '        self.min_ear = ear',
       '        ...',
       'elif self.state == "CLOSED":',
       '    if ear < self.min_ear:               # 가장 깊게 감은 값',
       '        self.min_ear = ear',
       '        ...',
       '    if ear > open_th:                    # 다시 뜸 → 1회',
       '        self.state = "OPEN"',
       '        return self._finish(n - 1)',
       '    ...                                  # v4 연속 깜빡임 나누기',
       '    if n - self.start + 1 > self.max_close:',
       '        self.state = "WAIT"              # 0.7초 넘게 감음 → 버림',
       '# _finish() · 속도 확인 뒤 완전 / 불완전',
       'ratio = self.min_ear / self.base         # 깊이',
       'incomplete = ratio >= self.k_incomplete  # 0.35'],
 hl=[(4,8),(14,16),(21,22)],
 targets=[i2['start'],i2['blink'],i2['inc']], badge_at={0:'l',1:'tr',2:'tr'}, route='top', lh=0.18)
# i3 대상 (크롭 720x768)
def fr(x0,y0,x1,y1): return [x0/720,(y0-230)/578,x1/720,(y1-230)/578]
S3=dict(title='Implementation ③ Statistics & Display',cur=['통계 · 화면 표시'],
 summary='깜빡임 이벤트를 최근 60초 창에 모아 분당 횟수와 불완전 비율을 실시간 표시',
 img=D+'i3.png',img_xywh=(0.95,2.25,4.3),caption='감지 중 화면: 영상 · EAR 그래프 · 통계',
 points=['프레임마다 EAR을 최근 10초 그래프에 추가','최근 60초 깜빡임 수 → 분당 횟수','최근 60초 중 불완전 깜빡임 비율'],
 file='main.py · 메인 루프  /  stats.py · BlinkStats',
 code=['# main.py · 프레임마다 (감지 중일 때)',
       'if out is not None:',
       '    r, l, avg = openness(out)            # 얼굴 없으면 avg = nan',
       'ev = bd.update(k, avg)',
       'if ev is not None:                       # 깜빡임 1회 확정',
       '    stats.add(t_act, ev["ratio"], ev["incomplete"])',
       '    alert.add(t_act, ev["ratio"], ev["incomplete"])',
       'dash.push(avg, bd.base, ev)              # 그래프에 추가',
       'rate = stats.per_minute(t_act)',
       'inc = stats.incomplete_ratio(t_act)',
       'view = dash.render(frame, {"rate": rate, "inc": inc, ...})',
       '',
       '# stats.py · BlinkStats (window = 60초)',
       'def per_minute(self, now_sec):',
       '    self._trim(now_sec)                  # 창 밖 기록 버림',
       '    span = min(now_sec, self.window)',
       '    if span < self.min_sec:              # 10초 전엔 표시 안 함',
       '        return None',
       '    return len(self.recent) * 60.0 / span',
       '',
       'def incomplete_ratio(self, now_sec):',
       '    self._trim(now_sec)',
       '    n = len(self.recent)',
       '    if n < self.min_count:               # 5회 미만',
       '        return None',
       '    n_inc = sum(1 for _, _, inc in self.recent if inc)',
       '    return n_inc / n'],
 hl=[(7,7),(13,18),(20,27)],
 targets=[fr(6,603,446,750),fr(456,606,632,636),fr(456,637,604,667)], badge_at={1:'r',2:'r'}, lh=0.165)

lay=prs.slides[6].slide_layout
build(S1,lay,7); build(S2,lay,8); build(S3,lay,9)
prs.save(OUT); print('saved')
