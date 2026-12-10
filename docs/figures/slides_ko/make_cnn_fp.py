"""Challenge ③ 그림: 같은 사람·같은 3초 클립(GRID s7 praczn)에서 EAR_new 와 CNN 뜬 정도 비교.
(a) 뜬 눈 (b) 실제 깜빡임: 둘 다 감음 판정 (c) 아래를 봄: CNN 만 감음 판정 → 오검출."""
import json, numpy as np, cv2 as cv, matplotlib.pyplot as plt
import make_slide_figs as M
r, s = np.load('praczn_sig.npy'); box = json.load(open('praczn_box.json'))
VID = '/home/claude/cnnfig/praczn.mpg'
cap = cv.VideoCapture(VID); frames = []
while True:
    ok, f = cap.read()
    if not ok: break
    frames.append(f)
def crop(i):
    cx, cy, w = box[i]; W = w * 1.45; H = W / 2.3
    c = frames[i][int(cy - H / 2):int(cy + H / 2), int(cx - W / 2):int(cx + W / 2)]
    return cv.cvtColor(cv.resize(c, (460, 200), interpolation=cv.INTER_CUBIC), cv.COLOR_BGR2RGB)
P = [('a', 40, '#2E8B57', 'o', '뜬 눈'), ('b', 16, '#C0392B', 's', '깜빡임'), ('c', 68, '#555555', 'D', '아래를 봄')]
CE, CC = '#2E5C99', '#8E44AD'
fig = plt.figure(figsize=(7.4, 5.0))
gs = fig.add_gridspec(2, 3, height_ratios=[1, 1.55], hspace=0.22, wspace=0.08, left=0.1, right=0.98, top=0.95, bottom=0.11)
for k, (lab, i, col, mk, name) in enumerate(P):
    ax = fig.add_subplot(gs[0, k]); ax.imshow(crop(i)); ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values(): sp.set_edgecolor(col); sp.set_linewidth(2.4)
    ax.set_title(f'({lab}) {name}', fontsize=12, fontweight='bold', color=M.DARK, loc='left')
ax = fig.add_subplot(gs[1, :])
t = np.arange(len(r)) / 25.0
ax.axhline(0.75, color='#999999', ls='--', lw=1.1)
ax.plot(t, r, color=CE, lw=2.2, label='EAR_new')
ax.plot(t, s, color=CC, lw=2.2, label='CNN 뜬 정도')
for lab, i, col, mk, name in P:
    ax.plot(t[i], min(r[i], s[i]), mk, ms=9, color=col, mec='white', mew=1.2, zorder=5)
    ax.text(t[i], min(r[i], s[i]) - 0.13, f'({lab})', ha='center', va='top', fontsize=12, fontweight='bold', color=col)
ax.text(t[68] - 0.08, 0.5, 'CNN 만 감음 판정\n오검출', ha='right', va='center', fontsize=11, color=CC)
ax.text(t[24] + 0.05, 0.3, '둘 다 감음 판정', ha='left', va='center', fontsize=11, color=M.DARK)
ax.text(0.02, 0.78, '판정 기준', fontsize=10, color='#777777')
ax.set_ylim(-0.25, 1.25); ax.set_xlim(0, t[-1]); ax.set_yticks([0, 0.5, 1.0])
ax.set_xlabel('시간 (초)', fontsize=12); M.clean(ax)
ax.legend(loc='lower right', fontsize=11, frameon=False, ncol=2, bbox_to_anchor=(1.0, -0.02))
ax.set_title('(d) 같은 3초 동안의 판정 신호', fontsize=12, fontweight='bold', color=M.DARK, loc='left')
fig.savefig(M.OUT / 'cnn_false_alarm.png', dpi=200)
