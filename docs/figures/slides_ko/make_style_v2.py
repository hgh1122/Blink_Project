"""사용자 확정 스타일(12/10)에 맞춘 7번·9번 그림 다시 그리기.
- depth_distribution_v2.png: 괄호 없음, 축 이름 '깊이 = min EAR / EAR avg', 9번 그래프와 같은 색·도형
- person_depth_v2.png: 데이터 이름(s7, s9 안경) 대신 9번 그래프의 '사람 n', 괄호 없음"""
import json, numpy as np, matplotlib.pyplot as plt
from PIL import Image
import make_slide_figs as M
CF, CI = '#2E5C99', '#E07B00'          # 완전 ● / 불완전 ▲ (9번 그래프와 같음)
# ---- 7번: 깊이 분포 ----
full, part = [], []
for t in [p.stem for p in sorted(M.LAB.glob('*.json')) if (M.CACHE / f'{p.stem}_eval.npz').exists()]:
    base = M.base_of(t); ear = np.load(M.CACHE / f'{t}_eval.npz'); lab = json.load(open(M.LAB / f'{t}.json'))
    for clip, bl in lab.items():
        if clip not in ear.files: continue
        for s, e, inc in bl:
            seg = ear[clip][s:e + 1]
            if np.all(np.isnan(seg)): continue
            (part if inc else full).append(float(np.nanmin(seg) / base))
rng = np.random.default_rng(0)
fig, ax = plt.subplots(figsize=(6.2, 3.4))
ax.axvspan(0, 0.35, color=CF, alpha=0.06); ax.axvspan(0.35, 0.8, color=CI, alpha=0.07)
ax.scatter(full, 1 + rng.uniform(-0.18, 0.18, len(full)), s=26, marker='o', color=CF, alpha=0.6, lw=0)
ax.scatter(part, 0 + rng.uniform(-0.18, 0.18, len(part)), s=46, marker='^', color=CI, edgecolor='black', lw=0.4)
ax.axvline(0.35, color='#1E8449', lw=2.2)
ax.text(0.36, 1.47, '평균 EAR 기준 0.35', color='#1E8449', fontsize=14, fontweight='bold', va='center')
ax.set_yticks([1, 0], [f'완전히 감음\n{len(full)}회', f'불완전\n{len(part)}회'], fontsize=14)
ax.set_ylim(-0.6, 1.65); ax.set_xlim(0, 0.8)
ax.set_xlabel('깊이 = min EAR / EAR avg', fontsize=14, labelpad=8)
ax.tick_params(axis='y', length=0, pad=10); M.clean(ax); ax.spines['left'].set_visible(False)
fig.tight_layout(); fig.savefig(M.OUT / 'depth_distribution_v2.png', dpi=200); plt.close(fig)
# ---- 9번: 사람마다 다른 '완전히 감음' (사진) ----
old = Image.open(M.OLD / 'per_person_threshold.png').convert('RGB')
xs = [(21, 380), (401, 760), (781, 1139), (1160, 1519)]; rows = [(150, 327), (378, 556)]
# 오른쪽 그래프 순서(s7,s11,s1,s5,s2,s8,s9 = 사람 1~7)에 맞춘 이름
titles = ['사람 1 · 완전히 감음', '사람 7 · 완전히 감음', '사람 7 · 불완전', '사람 5 · 불완전']
vals = [0.10, 0.33, 0.44, 0.46]
fig, axes = plt.subplots(2, 4, figsize=(12, 4.6))
fig.subplots_adjust(left=0.085, right=0.995, top=0.9, bottom=0.01, hspace=0.32, wspace=0.06)
for c, (x0, x1) in enumerate(xs):
    col = CF if vals[c] < 0.35 else CI
    for r, (y0, y1) in enumerate(rows):
        a = axes[r, c]; a.imshow(np.asarray(old.crop((x0, y0, x1, y1)))); a.set_xticks([]); a.set_yticks([])
        for sp in a.spines.values():
            sp.set_visible(r == 1); sp.set_edgecolor(col); sp.set_linewidth(2.2)
    axes[0, c].set_title(titles[c], fontsize=15, color=M.DARK, pad=8)
    axes[1, c].set_title(f'깊이 {vals[c]:.2f}', fontsize=17, fontweight='bold', color=col, pad=6)
axes[0, 0].set_ylabel('뜸', fontsize=15, rotation=0, labelpad=30, va='center')
axes[1, 0].set_ylabel('가장\n감았을 때', fontsize=14, rotation=0, labelpad=40, va='center')
fig.savefig(M.OUT / 'person_depth_v2.png', dpi=200)
