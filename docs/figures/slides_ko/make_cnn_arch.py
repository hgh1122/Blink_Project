"""CNN 구성 그림 (논문식) + 실제 특징 맵: 같은 모델에 뜬 눈·감은 눈 패치를 넣어 각 단계 출력을 그림.
각 단계는 채널 3개(뜬 눈 입력에서 활성이 큰 순)를 겹쳐 표시, 크기는 가로세로 크기에 비례.
Dense 128 은 막대 띠, 마지막은 감음 확률 값."""
import numpy as np, matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
import make_slide_figs as M
F = np.load('cnn_feats.npz')
def get(prefix): return [F[k] for k in F.files if k.split('_', 1)[1] == prefix][0]
stages = [('입력 32×32×1', '눈 패치', get('random_contrast')), ('32×32×32', 'Conv 32', get('conv2d')),
          ('16×16×32', 'Pool', get('max_pooling2d')), ('16×16×64', 'Conv 64', get('conv2d_1')),
          ('8×8×64', 'Pool', get('max_pooling2d_1')), ('8×8×128', 'Conv 128', get('conv2d_2')),
          ('4×4×128', 'Pool', get('max_pooling2d_2'))]
dense = get('dense'); prob = get('dense_1').ravel()
fig, ax = plt.subplots(figsize=(12, 4.6)); ax.set_xlim(-5, 120); ax.set_ylim(0, 46); ax.axis('off')
ROWS = {0: 31.5, 1: 13.5}                              # 뜬 눈 / 감은 눈 행의 가운데 높이
def arrow(x0, x1, y):
    ax.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle='-|>', mutation_scale=8, lw=0.8, color='black'))
X = [5, 19, 31, 42.5, 53.5, 63.5, 73]
SZ = {32: 9.0, 16: 6.4, 8: 4.6, 4: 3.4}                # 한 장 크기(가로세로 칸)
for j, (dim, name, a) in enumerate(stages):
    side = a.shape[1]; s = SZ[side]
    if a.shape[-1] == 1: ch = [0]
    else: ch = list(np.argsort(-a[0].mean(axis=(0, 1)))[:3])
    lo, hi = a[..., ch].min(), a[..., ch].max() + 1e-6
    for r, yc in ROWS.items():
        n = len(ch); off = 1.1
        for k, c in enumerate(reversed(ch)):
            dx = (n - 1 - k) * off; x0 = X[j] - s / 2 + dx - (n - 1) * off / 2; y0 = yc - s / 2 + dx * 0.9 - (n - 1) * off * 0.45
            img = a[r, :, :, c]
            cmap = 'gray' if a.shape[-1] == 1 else 'magma'
            ax.imshow(img, cmap=cmap, vmin=0 if cmap == 'gray' else lo, vmax=1 if cmap == 'gray' else hi,
                      extent=[x0, x0 + s, y0, y0 + s], zorder=3 + k, interpolation='nearest')
            ax.add_patch(Rectangle((x0, y0), s, s, fill=False, ec='black', lw=0.6, zorder=3 + k))
        if j < len(stages) - 1:
            arrow(X[j] + s / 2 + 1.6, X[j + 1] - SZ[stages[j + 1][2].shape[1]] / 2 - 1.3, yc)
    ax.text(X[j], 44.5, dim, ha='center', va='center', fontsize=9, color=M.GRAY)
    ax.text(X[j], 2.2, name, ha='center', va='center', fontsize=10.5, color=M.DARK, fontweight='bold' if j == 0 else 'normal')
# Dense 128 띠
xd = 84
for r, yc in ROWS.items():
    arrow(X[-1] + 3.3, xd - 1.6, yc)
    v = dense[r][None, :].T
    ax.imshow(v, cmap='Blues', vmin=0, vmax=dense.max(), extent=[xd - 1, xd + 1, yc - 8, yc + 8], aspect='auto', zorder=3)
    ax.add_patch(Rectangle((xd - 1, yc - 8), 2, 16, fill=False, ec='black', lw=0.6, zorder=4))
    arrow(xd + 1.6, 92.4, yc)
    ax.text(96.5, yc + 1.2, f'{prob[r]:.2f}', ha='center', va='center', fontsize=13, fontweight='bold', color='#8E44AD')
    ax.text(96.5, yc - 2.2, '감음 확률', ha='center', va='center', fontsize=9, color=M.GRAY)
    arrow(100.8, 105.3, yc)
ax.text(xd, 44.5, 'Dropout 0.5', ha='center', va='center', fontsize=9, color=M.GRAY)
ax.text(xd, 2.2, 'Dense 128', ha='center', va='center', fontsize=10.5, color=M.DARK)
ax.text(96.5, 2.2, '출력', ha='center', va='center', fontsize=10.5, color=M.DARK)
# 깜빡임 감지 모델 (두 행 공통)
ax.add_patch(Rectangle((105.5, 9), 13.5, 27, fill=False, ec='black', lw=0.9))
ax.text(112.25, 22.5, '깜빡임\n감지 모델', ha='center', va='center', fontsize=11, color=M.DARK)
ax.text(-0.5, ROWS[0], '뜸', ha='right', va='center', fontsize=11, color=M.DARK)
ax.text(-0.5, ROWS[1], '감음', ha='right', va='center', fontsize=11, color=M.DARK)
fig.savefig(M.OUT / 'cnn_architecture.png', dpi=200, bbox_inches='tight', pad_inches=0.05)
