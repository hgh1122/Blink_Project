"""그림 3 그래프: 점 (a) 뜬 눈 ○초록, (b) 불완전 △주황, (c) 완전 □빨강 + 슬라이드 좌표 변환용 JSON."""
import json,numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
d=json.load(open('/tmp/talk_ev.json')); ears=np.array(d['ears'],float)
S,E=3150,3420; fps=25.0
y=ears[S:E].copy(); y[y<0]=np.nan; base=np.nanmedian(y); y=y/base; t=(np.arange(S,E)-S)/fps
fm.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'); plt.rcParams['font.family']='Noto Sans CJK JP'
FW,FH,DPI=7.2,3.3,300
fig,ax=plt.subplots(figsize=(FW,FH),dpi=DPI)
ax.plot(t,y,color='#5B6B80',lw=1.5)
PTS={'a':(3330,'o','#2E8B57'),'b':(3281,'^','#E07B00'),'c':(3193,'s','#C0392B')}
for k,(f,m,c) in PTS.items():
    ax.plot((f-S)/fps,ears[f]/base,m,ms=9,mfc=c,mec='white',mew=1.2,zorder=5)
ax.set_ylim(-0.05,1.3); ax.set_xlim(0,t[-1]); ax.set_yticks([0,0.5,1.0]); ax.set_yticklabels(['0','0.5','1'])
ax.set_ylabel('눈 개방도 (평소 = 1)',fontsize=11,color='#333'); ax.set_xlabel('시간 (초)',fontsize=11,color='#333')
for s in ('top','right'): ax.spines[s].set_visible(False)
for s in ('left','bottom'): ax.spines[s].set_color('#999')
ax.tick_params(colors='#555',labelsize=10)
plt.tight_layout(pad=0.3); fig.canvas.draw()
def px(xd,yd):  # 데이터 → 그림 안 인치 (왼쪽 위 원점)
    X,Y=ax.transData.transform((xd,yd)); return X/DPI, FH-Y/DPI
out={'fig':[FW,FH],'pts':{k:px((f-S)/fps,ears[f]/base) for k,(f,m,c) in PTS.items()},
     'lane':{'top':px(0,1.24)[1],'mid':px(0,0.10)[1],'bot':px(0,0.02)[1]},'right':px(t[-1],0)[0]}
json.dump(out,open('fig3_map.json','w')); fig.savefig('fig3_ear.png',facecolor='white'); print(out)
