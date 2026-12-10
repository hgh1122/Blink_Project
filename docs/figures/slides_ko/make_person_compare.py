"""9번 대체 그림: 불완전 판정 기준 두 방식 한 그래프 비교 (GRID 7명, 라벨 깜빡임 427개).
점선 = 사람별 자동 기준(보정 구간 중앙값 + 0.15), 실선 = EAR_avg × 0.35 고정(현재 사용).
x축 아래 숫자 = 사람별 잘못 판정 수 (자동 / 고정)."""
import json, numpy as np, matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import make_slide_figs as M
d=json.load(open('person_pts.json')); auto=json.load(open('auto_th.json'))
order=['s7','s11','s1','s5','s2','s8','s9']
rng=np.random.default_rng(0)
fig,ax=plt.subplots(figsize=(7.4,3.9))
ea=ef=0; labels=[]
for i,s in enumerate(order):
    p=np.array(d[s][1]); r=p[:,1]; inc=p[:,2]==1; x=i+rng.uniform(-0.2,0.2,len(r))
    ax.scatter(x[~inc],r[~inc],s=13,marker='o',color='#2E5C99',alpha=0.5,lw=0,zorder=2)
    ax.scatter(x[inc],r[inc],s=26,marker='^',color='#E07B00',edgecolor='black',lw=0.4,zorder=3)
    ax.plot([i-0.38,i+0.38],[auto[s]]*2,color='#777777',lw=2,ls=(0,(3,2)),zorder=4)
    a=int(np.sum((r>=auto[s])!=inc)); f=int(np.sum((r>=0.35)!=inc)); ea+=a; ef+=f
    labels.append(f"{s}{' (안경)' if s=='s9' else ''}\n{a} / {f}")
ax.axhline(0.35,color='black',lw=1.6,zorder=1)
ax.set_xticks(range(len(order))); ax.set_xticklabels(labels,fontsize=11)
ax.text(-0.75,-0.115,'잘못 판정\n자동 / 고정',fontsize=10,ha='right',va='top',color=M.GRAY,transform=ax.transData,clip_on=False)
ax.set_ylim(0,0.72); ax.set_yticks([0,0.35,0.7]); ax.set_xlim(-0.6,len(order)-0.4)
ax.set_ylabel('깊이 (최소 EAR ÷ EAR_avg)',fontsize=12); M.clean(ax)
h=[Line2D([],[],color='#777777',lw=2,ls=(0,(3,2)),label=f'사람별 자동 기준 (잘못 판정 {ea})'),
   Line2D([],[],color='black',lw=1.6,label=f'EAR_avg × 0.35 고정 · 현재 사용 (잘못 판정 {ef})'),
   Line2D([],[],marker='o',ls='',color='#2E5C99',label='완전'),
   Line2D([],[],marker='^',ls='',color='#E07B00',markeredgecolor='black',label='불완전')]
ax.legend(handles=h,loc='upper left',fontsize=10,frameon=False,ncol=2,bbox_to_anchor=(0,1.17))
fig.tight_layout(); fig.savefig(M.OUT/'person_threshold_compare.png',dpi=200)
