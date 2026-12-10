"""한 슬라이드용 합본: (a) CNN 구성·단계별 특징 맵 (b) 같은 3초 클립에서 EAR vs CNN 오검출.
슬라이드 본문 영역(약 12.4 x 4.9 인치) 실제 크기로 그려 글자 크기 유지."""
import json, numpy as np, cv2 as cv, matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
import make_slide_figs as M
fig = plt.figure(figsize=(12.4, 5.0))
# ---------- (a) CNN 구성 ----------
ax = fig.add_axes([0.0, 0.5, 1.0, 0.455]); ax.set_xlim(-6, 119); ax.set_ylim(0, 25.2); ax.axis('off')
F = np.load('cnn_feats.npz')
def get(p): return [F[k] for k in F.files if k.split('_', 1)[1] == p][0]
stages = [('32×32×1', '눈 패치', get('random_contrast')), ('32×32×32', 'Conv 32', get('conv2d')),
          ('16×16×32', 'Pool', get('max_pooling2d')), ('16×16×64', 'Conv 64', get('conv2d_1')),
          ('8×8×64', 'Pool', get('max_pooling2d_1')), ('8×8×128', 'Conv 128', get('conv2d_2')),
          ('4×4×128', 'Pool', get('max_pooling2d_2'))]
dense = get('dense'); prob = get('dense_1').ravel()
ROWS = {0: 15.6, 1: 7.4}; X = [3, 17, 29, 40, 50, 59.5, 68]; SZ = {32: 6.4, 16: 4.6, 8: 3.4, 4: 2.5}
def arrow(a, x0, x1, y):
    a.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle='-|>', mutation_scale=7, lw=0.8, color='black'))
for j, (dim, name, f) in enumerate(stages):
    s = SZ[f.shape[1]]
    ch = [0] if f.shape[-1] == 1 else list(np.argsort(-f[0].mean(axis=(0, 1)))[:3])
    lo, hi = f[..., ch].min(), f[..., ch].max() + 1e-6
    for r, yc in ROWS.items():
        n = len(ch); off = 0.75
        for k, c in enumerate(reversed(ch)):
            dx = (n - 1 - k) * off; x0 = X[j] - s / 2 + dx - (n - 1) * off / 2; y0 = yc - s / 2 + dx * 0.9 - (n - 1) * off * 0.45
            gray = f.shape[-1] == 1
            ax.imshow(f[r, :, :, c], cmap='gray' if gray else 'magma', vmin=0 if gray else lo, vmax=1 if gray else hi,
                      extent=[x0, x0 + s, y0, y0 + s], zorder=3 + k, interpolation='nearest')
            ax.add_patch(Rectangle((x0, y0), s, s, fill=False, ec='black', lw=0.5, zorder=3 + k))
        if j < len(stages) - 1:
            arrow(ax, X[j] + s / 2 + 1.3, X[j + 1] - SZ[stages[j + 1][2].shape[1]] / 2 - 1.0, yc)
    ax.text(X[j], 21.3, dim, ha='center', va='center', fontsize=8.5, color=M.GRAY)
    ax.text(X[j], 1.2, name, ha='center', va='center', fontsize=10, color=M.DARK)
xd = 78.5
for r, yc in ROWS.items():
    arrow(ax, X[-1] + 2.4, xd - 1.3, yc)
    ax.imshow(dense[r][None, :].T, cmap='Blues', vmin=0, vmax=dense.max(), extent=[xd - 0.8, xd + 0.8, yc - 3.4, yc + 3.4], aspect='auto', zorder=3)
    ax.add_patch(Rectangle((xd - 0.8, yc - 3.4), 1.6, 6.8, fill=False, ec='black', lw=0.5, zorder=4))
    arrow(ax, xd + 1.3, 86.5, yc)
    ax.text(90.5, yc + 0.6, f'{prob[r]:.2f}', ha='center', va='center', fontsize=12, fontweight='bold', color='#8E44AD')
    ax.text(90.5, yc - 1.7, '감음 확률', ha='center', va='center', fontsize=8.5, color=M.GRAY)
    arrow(ax, 94.5, 99.3, yc)
ax.text(xd, 21.3, 'Dropout 0.5', ha='center', va='center', fontsize=8.5, color=M.GRAY)
ax.text(xd, 1.2, 'Dense 128', ha='center', va='center', fontsize=10, color=M.DARK)
ax.text(90.5, 1.2, '출력', ha='center', va='center', fontsize=10, color=M.DARK)
ax.add_patch(Rectangle((99.5, 4.4), 13, 14.2, fill=False, ec='black', lw=0.9))
ax.text(106, 11.5, '깜빡임\n감지 모델', ha='center', va='center', fontsize=10.5, color=M.DARK)
for r, t in ((0, '뜸'), (1, '감음')): ax.text(-1.6, ROWS[r], t, ha='right', va='center', fontsize=10, color=M.DARK)
fig.text(0.006, 0.975, '(a) CNN 구성과 단계별 특징 맵', ha='left', va='center', fontsize=11.5, fontweight='bold', color=M.DARK)
# ---------- (b) 같은 3초 클립 ----------
r_, s_ = np.load('praczn_sig.npy'); box = json.load(open('praczn_box.json'))
cap = cv.VideoCapture('/home/claude/cnnfig/praczn.mpg'); frames = []
while True:
    ok, f = cap.read()
    if not ok: break
    frames.append(f)
def crop(i):
    cx, cy, w = box[i]; W = w * 1.45; H = W / 2.3
    c = frames[i][int(cy - H / 2):int(cy + H / 2), int(cx - W / 2):int(cx + W / 2)]
    return cv.cvtColor(cv.resize(c, (460, 200), interpolation=cv.INTER_CUBIC), cv.COLOR_BGR2RGB)
P = [(40, '#2E8B57', 'o', '뜬 눈'), (16, '#C0392B', 's', '깜빡임'), (68, '#555555', 'D', '아래를 봄')]
fig.text(0.006, 0.465, '(b) 같은 3초 클립에서 EAR vs CNN 판정', ha='left', va='center', fontsize=11.5, fontweight='bold', color=M.DARK)
for k, (i, col, mk, name) in enumerate(P):
    a = fig.add_axes([0.03 + k * 0.0, 0.305 - k * 0.0, 0.0, 0.0])  # placeholder (아래에서 다시 배치)
    a.remove()
PH = 0.108; PW = 0.142
for k, (i, col, mk, name) in enumerate(P):
    a = fig.add_axes([0.028, 0.31 - k * (PH + 0.032), PW, PH]); a.imshow(crop(i)); a.set_xticks([]); a.set_yticks([])
    for sp in a.spines.values(): sp.set_edgecolor(col); sp.set_linewidth(2)
    a.text(1.04, 0.5, name, transform=a.transAxes, ha='left', va='center', fontsize=10, color=col, fontweight='bold')
b = fig.add_axes([0.32, 0.1, 0.665, 0.32])
t = np.arange(len(r_)) / 25.0
b.axhline(0.75, color='#999999', ls='--', lw=1)
b.plot(t, r_, color='#2E5C99', lw=2, label='EAR_new'); b.plot(t, s_, color='#8E44AD', lw=2, label='CNN 뜬 정도')
for i, col, mk, name in P:
    b.plot(t[i], min(r_[i], s_[i]), mk, ms=8, color=col, mec='white', mew=1.1, zorder=5)
b.text(t[68] - 0.06, 0.45, 'CNN 만 감음 판정 · 오검출', ha='right', va='center', fontsize=10, color='#8E44AD')
b.text(t[24] + 0.05, 0.3, '둘 다 감음 판정', ha='left', va='center', fontsize=10, color=M.DARK)
b.text(0.02, 0.8, '판정 기준', fontsize=9, color='#777777')
b.set_ylim(-0.1, 1.25); b.set_xlim(0, t[-1]); b.set_yticks([0, 0.5, 1.0]); b.tick_params(labelsize=9)
b.set_xlabel('시간 (초)', fontsize=10, labelpad=1); M.clean(b)
b.legend(loc='lower right', fontsize=9.5, frameon=False, ncol=2, bbox_to_anchor=(1.0, 1.02))
fig.savefig(M.OUT / 'cnn_slide_combined.png', dpi=200)
