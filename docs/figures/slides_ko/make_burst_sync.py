"""8번 영상 (3번째 인자 vertical이면 위: 영상 / 아래: 그래프): 왼쪽 GRID s1 원본 클립 + 오른쪽 EAR_new Before/After 그래프, 커서가 영상 시간에 맞춰 이동.
After 패널의 'n회' 표시는 커서가 그 깜빡임 끝을 지나갈 때 나타남. 0.25배속."""
import sys, subprocess
import numpy as np, cv2 as cv
import matplotlib.pyplot as plt
import make_slide_figs as M
VID=sys.argv[1]; OUTMP4=sys.argv[2]
VERT=len(sys.argv)>3 and sys.argv[3]=="vertical"
base=M.base_of("s1"); e=np.load(M.CACHE/"s1_eval.npz")["bgin3a"]
t=np.arange(len(e))/M.FPS; r=e/base; lo,hi=0.88,2.32
cols=["#2E5C99","#6E93C6","#8FADD1"]
ev4=[x for x in M.run(e,base,M.V4) if lo<=x["start"]/M.FPS<=hi]
DPI=100; W,H=(560,440) if VERT else (760,450)
def background(n_show):
    fig,axes=plt.subplots(2,1,figsize=(W/DPI,H/DPI),dpi=DPI,sharex=True)
    for ax,title in ((axes[0],"Before"),(axes[1],"After")):
        ax.plot(t,r,color=M.DARK,lw=2); ax.axhline(0.75,color=M.GRAY,ls=":",lw=1.2)
        ax.set_ylim(-0.05,1.15); ax.set_xlim(lo,hi); M.clean(ax)
        ax.set_ylabel(r"$\mathrm{EAR}_{new}$",fontsize=14)
        ax.set_title(title,loc="left",fontsize=15,fontweight="bold",color=M.DARK)
    axes[0].axvspan(1.28,2.08,color=M.GRAY,alpha=0.15)
    if n_show==len(ev4): axes[0].text(1.68,0.9,"긴 감음 1번 → 0회",ha="center",fontsize=12,color=M.DARK)
    for k,x in enumerate(ev4[:n_show]):
        axes[1].axvspan(x["start"]/M.FPS,(x["end"]+1)/M.FPS,color=cols[k%3],alpha=0.25)
        axes[1].text((x["start"]+x["end"]+1)/2/M.FPS,0.9,f"{k+1}회",ha="center",fontsize=15,fontweight="bold",color=cols[k%3])
    axes[1].set_xlabel("시간 (초)",fontsize=13)
    fig.tight_layout(pad=0.4); fig.canvas.draw()
    img=cv.cvtColor(np.asarray(fig.canvas.buffer_rgba())[:,:,:3],cv.COLOR_RGB2BGR).copy()
    # 데이터 x → 픽셀 x, 두 패널의 y 범위
    x0=axes[0].transData.transform((lo,0))[0]; x1=axes[0].transData.transform((hi,0))[0]
    ys=[(H-a.transData.transform((0,1.15))[1],H-a.transData.transform((0,-0.05))[1]) for a in axes]
    yv=lambda a,v: H-a.transData.transform((0,v))[1]
    plt.close(fig); return img,(x0,x1),ys,[(a) for a in axes],yv
bgs=[background(k) for k in range(len(ev4)+1)]
cap=cv.VideoCapture(VID); fr=[]
while True:
    ok,f=cap.read()
    if not ok: break
    fr.append(f)
w=cv.VideoWriter('/tmp/sync.avi',cv.VideoWriter_fourcc(*'MJPG'),25,(560,450+H) if VERT else (560+W,450))
SLOW=4
for i in range(22,59):
    vid=cv.resize(fr[i][20:245,40:320],(560,450),interpolation=cv.INTER_CUBIC)
    cv.rectangle(vid,(8,412),(150,442),(255,255,255),-1)
    cv.putText(vid,f't = {i/25:.2f} s',(14,434),cv.FONT_HERSHEY_SIMPLEX,0.6,(20,20,20),1,cv.LINE_AA)
    for k in range(SLOW):
        tt=i/25+k/(25*SLOW)
        n=sum(1 for x in ev4 if (x["end"]+1)/M.FPS<=tt)
        img,(x0,x1),ys,axes,yv=bgs[n]; img=img.copy()
        px=int(round(x0+(tt-lo)/(hi-lo)*(x1-x0)))
        val=np.interp(tt,t,r)
        for a,(ya,yb) in zip(axes,ys):
            cv.line(img,(px,int(ya)),(px,int(yb)),(60,60,200),2,cv.LINE_AA)
            cv.circle(img,(px,int(yv(a,val))),6,(60,60,200),-1,cv.LINE_AA)
        w.write(np.vstack([vid,img]) if VERT else np.hstack([vid,img]))
w.release()
subprocess.run(['ffmpeg','-loglevel','error','-y','-i','/tmp/sync.avi','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',OUTMP4],check=True)
