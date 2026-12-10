"""8번 그림: 연속 깜빡임 Before/After (눈 사진 줄 제거, 라벨 Before/After · avg · EAR_new)."""
import matplotlib.pyplot as plt
import numpy as np
import make_slide_figs as M
base=M.base_of("s1"); e=np.load(M.CACHE/"s1_eval.npz")["bgin3a"]
t=np.arange(len(e))/M.FPS; r=e/base; lo,hi=0.9,2.3
cols=["#2E5C99","#6E93C6","#8FADD1"]
fig,axes=plt.subplots(2,1,figsize=(6.6,4.4),sharex=True)
for ax,params,title in [(axes[0],M.V3,"Before"),(axes[1],M.V4,"After")]:
    ev=M.run(e,base,params)
    ax.plot(t,r,color=M.DARK,lw=2); ax.axhline(0.75,color=M.GRAY,ls=":",lw=1.2)
    ax.set_ylim(-0.05,1.15); ax.set_xlim(lo,hi)
    ax.set_ylabel(r"$\mathrm{EAR}_{new}$",fontsize=15); M.clean(ax)
    ax.set_title(title,loc="left",fontsize=16,fontweight="bold",color=M.DARK)
    if params is M.V3:
        ax.axvspan(1.28,2.08,color=M.GRAY,alpha=0.15)
        ax.text(1.68,0.92,"긴 감음 1번으로 보고 버림 → 0회",ha="center",fontsize=12.5,color=M.DARK)
    else:
        inbox=[x for x in ev if lo<=x["start"]/M.FPS<=hi]
        for k,x in enumerate(inbox):
            ax.axvspan(x["start"]/M.FPS,(x["end"]+1)/M.FPS,color=cols[k%3],alpha=0.25)
            ax.text((x["start"]+x["end"]+1)/2/M.FPS,0.92,f"{k+1}회",ha="center",fontsize=16,fontweight="bold",color=cols[k%3])
axes[1].set_xlabel("시간 (초)",fontsize=14)
fig.tight_layout(); fig.savefig(M.OUT/"burst_before_after_v2.png",dpi=200)
