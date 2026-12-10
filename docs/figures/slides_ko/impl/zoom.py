import json,numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'); plt.rcParams['font.family']='Noto Sans CJK JP'
e=np.array(json.load(open('/tmp/talk_ev.json'))['ears'],float)
base=0.305; cth=base*0.75; oth=base*0.80
n=np.arange(3187,3202); y=e[n]
FW,FH,DPI=5.3,2.35,250
fig,ax=plt.subplots(figsize=(FW,FH),dpi=DPI)
ax.axhline(base,color='#999',ls=':',lw=1); ax.text(n[-1]+0.3,base,'평소 0.305',va='center',fontsize=8.5,color='#777')
ax.axhline(oth,color='#2E8B57',lw=1); ax.text(n[-1]+0.3,oth+0.006,'열림 0.244',va='bottom',fontsize=8.5,color='#2E8B57')
ax.axhline(cth,color='#C0392B',lw=1); ax.text(n[-1]+0.3,cth-0.006,'닫힘 0.229',va='top',fontsize=8.5,color='#C0392B')
ax.axvspan(3191.5,3197.5,color='#E07B00',alpha=0.08)
ax.plot(n,y,'-',color='#152437',lw=1.4); ax.plot(n,y,'o',ms=3.5,color='#152437')
for k,v in zip(n,y):
    if False: ax.text(k-0.2 if k==3192 else k,v+(0.012 if k==3192 else (0.025 if k!=3193 else -0.04)),f'{v:.3f}',ha='right' if k==3192 else 'center',fontsize=8,color='#333')
ax.set_xlim(n[0]-0.5,n[-1]+0.5); ax.set_ylim(-0.02,0.36)
ax.set_xticks([3188,3190,3192,3194,3196,3198,3200]); ax.set_yticks([0,0.1,0.2,0.3])
ax.set_xlabel('프레임 n',fontsize=9.5); ax.set_ylabel('EAR',fontsize=9.5)
ax.tick_params(labelsize=8.5)
for s in ('top','right'): ax.spines[s].set_visible(False)
plt.tight_layout(pad=0.3); plt.subplots_adjust(right=0.86); fig.canvas.draw()
def fr(x,yv):
    X,Y=ax.transData.transform((x,yv)); return X/(FW*DPI),1-Y/(FH*DPI)
def bx(k,dx=0.45,dy=0.022):
    a=fr(k-dx,e[k]+dy); b=fr(k+dx,e[k]-dy); return [a[0],a[1],b[0],b[1]]
json.dump({'c':bx(3192),'m':bx(3193),'o':bx(3198)},open(__import__('os').path.join(__import__('os').path.dirname(__file__),'zoom.json'),'w'))
fig.savefig(__import__('os').path.join(__import__('os').path.dirname(__file__),'zoom.png'),facecolor='white')
