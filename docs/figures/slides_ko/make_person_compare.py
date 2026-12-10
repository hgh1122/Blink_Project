"""9번 대체 그림: 불완전 판정 기준 두 방식 비교 (GRID 7명, 라벨 깜빡임 427개). 괄호·데이터 이름 없이.
보라 점선 = 사람별 자동 기준, 초록 실선 = 평균 기준 EAR_avg × 0.35 (현재 사용).
아래 숫자 = 정답 라벨과 다르게 판정한 깜빡임 수 (윗줄 자동, 아랫줄 고정)."""
import json, numpy as np, matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import make_slide_figs as M
d=json.load(open('person_pts.json')); auto=json.load(open('auto_th.json'))
order=['s7','s11','s1','s5','s2','s8','s9']
CA,CF='#8E44AD','#1E8449'
rng=np.random.default_rng(0)
fig,ax=plt.subplots(figsize=(7.4,4.2))
ea=ef=0; A=[]; F=[]
for i,s in enumerate(order):
    p=np.array(d[s][1]); r=p[:,1]; inc=p[:,2]==1; x=i+rng.uniform(-0.2,0.2,len(r))
    ax.scatter(x[~inc],r[~inc],s=13,marker='o',color='#2E5C99',alpha=0.45,lw=0,zorder=2)
    ax.scatter(x[inc],r[inc],s=26,marker='^',color='#E07B00',edgecolor='black',lw=0.4,zorder=3)
    ax.plot([i-0.38,i+0.38],[auto[s]]*2,color=CA,lw=2.4,ls=(0,(3,1.6)),zorder=4)
    a=int(np.sum((r>=auto[s])!=inc)); f=int(np.sum((r>=0.35)!=inc)); A.append(a); F.append(f)
ax.axhline(0.35,color=CF,lw=2.2,zorder=1)
ax.set_xticks(range(len(order))); ax.set_xticklabels([f'사람 {i+1}' for i in range(len(order))],fontsize=11)
ax.set_ylim(0,0.72); ax.set_yticks([0,0.35,0.7]); ax.set_xlim(-0.6,len(order)-0.4)
ax.set_ylabel('깊이 = min EAR / EAR avg',fontsize=12); M.clean(ax)
# 아래 표: 정답과 다르게 판정한 수
tr=ax.get_xaxis_transform()
for k,(name,vals,c) in enumerate((('자동 기준 오판',A,CA),('평균 기준 오판',F,CF))):
    yy=-0.2-0.11*k
    ax.text(-0.65,yy,f'{name} · 합계 {sum(vals)}',transform=tr,ha='right',va='center',fontsize=10.5,color=c,fontweight='bold')
    for i,v in enumerate(vals):
        ax.text(i,yy,str(v),transform=tr,ha='center',va='center',fontsize=11,color=c,fontweight='bold')
h=[Line2D([],[],color=CA,lw=2.4,ls=(0,(3,1.6)),label='사람별 자동 기준'),
   Line2D([],[],color=CF,lw=2.2,label='평균 기준 EAR_avg × 0.35 · 현재 사용'),
   Line2D([],[],marker='o',ls='',color='#2E5C99',label='완전'),
   Line2D([],[],marker='^',ls='',color='#E07B00',markeredgecolor='black',label='불완전')]
ax.legend(handles=h,loc='upper left',fontsize=10,frameon=False,ncol=2,bbox_to_anchor=(0,1.17))
fig.tight_layout(); fig.subplots_adjust(bottom=0.27,left=0.24)
fig.savefig(M.OUT/'person_threshold_compare.png',dpi=200)
