"""9번 그림: 사람마다 다른 '완전히 감음' — Before(사람별 자동 기준) / After(평소 대비 35% 고정).
GRID 7명 라벨 깜빡임의 깊이(최소 EAR ÷ EAR_avg). ● 완전, ▲ 불완전, 빨간 원 = 잘못 판정."""
import json, numpy as np, matplotlib.pyplot as plt
import make_slide_figs as M
d=json.load(open('person_pts.json')); auto=json.load(open('auto_th.json'))
order=['s7','s11','s1','s5','s2','s8','s9']
names={'s9':'s9\n(안경)'}
rng=np.random.default_rng(0)
fig,axes=plt.subplots(2,1,figsize=(6.6,4.6),sharex=True)
for ax,mode,title in ((axes[0],'auto','Before: 사람별 자동 기준'),(axes[1],'fixed','After: 평소 대비 35% 고정')):
    nerr=0
    for i,s in enumerate(order):
        p=np.array(d[s][1]); r=p[:,1]; inc=p[:,2]==1; x=i+rng.uniform(-0.18,0.18,len(r))
        th=auto[s] if mode=='auto' else 0.35
        ax.scatter(x[~inc],r[~inc],s=14,marker='o',color='#2E5C99',alpha=0.55,lw=0,zorder=2)
        ax.scatter(x[inc],r[inc],s=26,marker='^',color='#E07B00',edgecolor='black',lw=0.4,zorder=3)
        err=(r>=th)!=inc; nerr+=err.sum()
        ax.scatter(x[err],r[err],s=90,facecolor='none',edgecolor='#C0392B',lw=1.4,zorder=4)
        if mode=='auto': ax.plot([i-0.35,i+0.35],[th,th],color='black',lw=1.4)
    if mode=='fixed': ax.axhline(0.35,color='black',lw=1.4)
    ax.set_ylim(0,0.72); ax.set_yticks([0,0.35,0.7]); M.clean(ax)
    ax.set_ylabel('깊이',fontsize=13)
    ax.set_title(f'{title}   (잘못 판정 {nerr})',loc='left',fontsize=14,fontweight='bold',color=M.DARK)
axes[1].set_xticks(range(len(order))); axes[1].set_xticklabels([names.get(s,s) for s in order],fontsize=12)
fig.tight_layout(); fig.savefig(M.OUT/'person_before_after.png',dpi=200)
