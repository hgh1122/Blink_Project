import sys,os,json; sys.path.insert(0,'.')
import numpy as np, cv2 as cv
from src.face_eye import FaceEyeDetector
from src.openness import openness
cap=cv.VideoCapture('data/talking_face/talkingFace/talking.avi'); cap.set(cv.CAP_PROP_POS_FRAMES,3330); ok,f=cap.read()
det=FaceEyeDetector(blendshapes=False); out=det.detect(f,0)
er,el,e=openness(out)
img=f.copy(); H,W=img.shape[:2]
for x,y in out['all']: cv.circle(img,(int(x),int(y)),1,(235,235,235),-1,cv.LINE_AA)
# 눈 6점 + 선
for name in ('right','left'):
    p=out[name].astype(int)
    cv.line(img,tuple(p[0]),tuple(p[3]),(0,123,224),2,cv.LINE_AA)
    cv.line(img,tuple(p[1]),tuple(p[5]),(153,92,46),2,cv.LINE_AA); cv.line(img,tuple(p[2]),tuple(p[4]),(153,92,46),2,cv.LINE_AA)
    for q in p: cv.circle(img,tuple(q),3,(255,255,255),-1,cv.LINE_AA); cv.circle(img,tuple(q),3,(40,40,40),1,cv.LINE_AA)
# 얼굴 영역으로 자르기
P=out['all']; x0,y0=P.min(0); x1,y1=P.max(0); cx,cy=(x0+x1)/2,(y0+y1)/2; s=max(x1-x0,y1-y0)*1.25
X0,Y0=int(cx-s/2),int(cy-s/2+10); crop=img[Y0:Y0+int(s),X0:X0+int(s)]
crop=cv.resize(crop,(800,800),interpolation=cv.INTER_CUBIC); k=800/s
def tf(x,y): return ((x-X0)*k/800,(y-Y0)*k/800)
# EAR 값 표시 (영상 아래)
pad=np.full((90,800,3),255,np.uint8)
from PIL import Image,ImageDraw,ImageFont
im=Image.fromarray(cv.cvtColor(np.vstack([crop,pad]),cv.COLOR_BGR2RGB)); d=ImageDraw.Draw(im)
fnt=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',40)
d.text((400,845),f'EAR = {e:.2f}',font=fnt,fill=(30,36,55),anchor='mm')
im.save('/home/claude/impl/i1.png')
Ht=890
eyes=np.vstack([out['right'],out['left']]); ex0,ey0=eyes.min(0); ex1,ey1=eyes.max(0)
a=tf(ex0-8,ey0-10); b=tf(ex1+8,ey1+10)
t={'face':[*tf(x0,y0),*tf(x1,y1)],'eyes':[a[0],a[1],b[0],b[1]],'ear':[0.25,(805)/Ht,0.75,(885)/Ht]}
# face/eyes y 는 800 기준 → 890 기준으로
for kk in ('face','eyes'): t[kk]=[t[kk][0],t[kk][1]*800/Ht,t[kk][2],t[kk][3]*800/Ht]
open('/home/claude/impl/i1.json','w').write(json.dumps({k:[float(v) for v in vs] for k,vs in t.items()})); print(t, e, flush=True)
os._exit(0)
