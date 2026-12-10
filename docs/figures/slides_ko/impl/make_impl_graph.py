import json,numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'); plt.rcParams['font.family']='Noto Sans CJK JP'
d=json.load(open('/tmp/talk_ev.json')); ears=np.array(d['ears'],float); ev=json.load(open('/tmp/ev2.json'))
S,E=3150,3420; fps=25.0
y=ears[S:E].copy(); y[y<0]=np.nan; base=np.nanmedian(y); y=y/base; t=(np.arange(S,E)-S)/fps
eb=[e for e in ev if e['minf']==3193][0]; ei=[e for e in ev if e['minf'] in (3280,3281)][0]
FW,FH,DPI=6.4,4.2,250
fig,ax=plt.subplots(figsize=(FW,FH),dpi=DPI)
ax.axhline(0.75,color='#555',ls='--',lw=1); ax.text(t[-1],0.77,'닫힘 기준 0.75',ha='right',va='bottom',fontsize=10,color='#555')
ax.axhline(0.35,color='#999',ls=':',lw=1.2); ax.text(t[-1],0.37,'불완전 기준 0.35',ha='right',va='bottom',fontsize=10,color='#777')
ax.axvspan((eb['start']-S)/fps,(eb['end']+1-S)/fps,color='#C0392B',alpha=0.12)
ax.axvspan((ei['start']-S)/fps,(ei['end']+1-S)/fps,color='#E07B00',alpha=0.15)
ax.plot(t,y,color='#152437',lw=1.6)
ib=eb['minf']; ii=ei['minf']
ax.plot((ib-S)/fps,ears[ib]/base,'s',ms=8,color='#C0392B',mec='white',mew=1)
ax.plot((ii-S)/fps,ears[ii]/base,'^',ms=9,color='#E07B00',mec='black',mew=0.6)
ax.set_ylim(-0.05,1.25); ax.set_xlim(0,t[-1]); ax.set_yticks([0,0.35,0.75,1.0])
ax.set_ylabel('EAR_new',fontsize=11,labelpad=8); ax.set_xlabel('시간 (초)',fontsize=11)
for s in ('top','right'): ax.spines[s].set_visible(False)
ax.tick_params(labelsize=9.5)
plt.tight_layout(pad=0.4); fig.canvas.draw()
def frac(xd,yd):
    X,Y=ax.transData.transform((xd,yd)); return X/(FW*DPI), 1-Y/(FH*DPI)
# 대상: ① 닫힘 진입 지점(첫 깜빡임 시작), ② 깜빡임 1회 구간(빨강), ③ 불완전 판정 점(주황)
s0=(eb['start']-S)/fps; e0=(eb['end']+1-S)/fps; si=(ei['start']-S)/fps; sei=(ei['end']+1-S)/fps
kk=[i for i in range(len(y)) if t[i]>8 and y[i]<0.75][0]; tc=t[kk-1]+(t[kk]-t[kk-1])*(y[kk-1]-0.75)/(y[kk-1]-y[kk])
ax.plot(tc,0.75,'o',ms=6,mfc='white',mec='#2E5C99',mew=1.6)
tg={'start':[*frac(tc-0.18,0.86),*frac(tc+0.18,0.64)],
    'blink':[*frac(s0,1.18),*frac(e0,-0.03)],
    'inc':[*frac(si-0.05,0.65),*frac(sei+0.05,0.25)]}
json.dump(tg,open('/home/claude/impl/i2.json','w'))
fig.savefig('/home/claude/impl/i2.png',facecolor='white')
