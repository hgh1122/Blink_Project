"""9번 그림(집중판): 새 사람 s8 — Before 사람별 자동 기준(0.63) vs After 평소 대비 35% 고정."""
import json, numpy as np, matplotlib.pyplot as plt
import make_slide_figs as M
d=json.load(open('person_pts.json')); auto=json.load(open('auto_th.json'))
p=np.array(d['s8'][1]); r=p[:,1]; inc=p[:,2]==1
x=np.random.default_rng(1).uniform(-0.25,0.25,len(r))
fig,axes=plt.subplots(1,2,figsize=(6.6,3.4),sharey=True)
for ax,th,title in ((axes[0],auto['s8'],'Before'),(axes[1],0.35,'After')):
    err=(r>=th)!=inc
    ax.scatter(x[~inc],r[~inc],s=55,marker='o',color='#2E5C99',zorder=2,label='완전')
    ax.scatter(x[inc],r[inc],s=80,marker='^',color='#E07B00',edgecolor='black',lw=0.5,zorder=3,label='불완전')
    ax.scatter(x[err],r[err],s=260,facecolor='none',edgecolor='#C0392B',lw=1.8,zorder=4)
    ax.axhline(th,color='black',lw=1.5)
    ax.text(0.52,th+0.015,f'기준 {th:.2f}',fontsize=11,ha='right',va='bottom')
    ax.set_xlim(-0.55,0.55); ax.set_xticks([]); ax.set_ylim(0,0.75); M.clean(ax)
    ax.set_title(f'{title}  (잘못 판정 {int(err.sum())}/{len(r)})',loc='left',fontsize=14,fontweight='bold',color=M.DARK)
axes[0].set_ylabel('깊이 (최소 EAR ÷ EAR_avg)',fontsize=12); axes[0].set_yticks([0,0.35,0.7])
fig.tight_layout(); fig.savefig(M.OUT/'person_s8_before_after.png',dpi=200)
