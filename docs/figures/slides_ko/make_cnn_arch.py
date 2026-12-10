"""CNN 구성 그림 (논문식): 눈 패치 32×32 → Conv·Pool ×3 → Dense 128 → 감음 확률 → 상태 머신.
블록 높이 = 가로세로 크기, 두께 = 채널 수에 비례. 모든 Conv 는 3×3, Pool 은 2×2."""
import numpy as np, matplotlib.pyplot as plt
from matplotlib.patches import Polygon, FancyArrowPatch, Rectangle
import make_slide_figs as M
po, pc = np.load('cnn_patch_open.npy'), np.load('cnn_patch_closed.npy')
fig, ax = plt.subplots(figsize=(11.5, 3.4)); ax.set_xlim(0, 115); ax.set_ylim(0, 34); ax.axis('off')
CY = 18; K = 0.5                                       # 가운데 높이, 깊이 기울기
def slab(xc, side, ch, fc):
    h = side; w = 0.8 + ch / 128 * 3.2; d = 2.2
    x = xc - (w + d) / 2; y = CY - h / 2
    for pts, a in (([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], 1),
                   ([[x, y + h], [x + w, y + h], [x + w + d, y + h + d * K], [x + d, y + h + d * K]], .8),
                   ([[x + w, y], [x + w + d, y + d * K], [x + w + d, y + h + d * K], [x + w, y + h]], .6)):
        ax.add_patch(Polygon(pts, fc=fc, ec='black', lw=0.8, alpha=a))
    return x, x + w + d
def arrow(x0, x1):
    ax.add_patch(FancyArrowPatch((x0, CY), (x1, CY), arrowstyle='-|>', mutation_scale=9, lw=0.9, color='black'))
def below(x, t, bold=False): ax.text(x, 3.6, t, ha='center', va='center', fontsize=10.5, fontweight='bold' if bold else 'normal', color=M.DARK)
def above(x, t): ax.text(x, 31.5, t, ha='center', va='center', fontsize=9, color=M.GRAY)
# 입력
for k, p in enumerate((po, pc)):
    y0 = CY + 1 if k == 0 else CY - 10
    ax.imshow(p, cmap='gray', extent=[2, 11, y0, y0 + 9], zorder=3)
    ax.add_patch(Rectangle((2, y0), 9, 9, fill=False, ec='black', lw=0.8, zorder=4))
ax.set_aspect('auto'); below(6.5, '눈 패치', True); above(6.5, '32×32×1')
layers = [('Conv 32', 32 * 0.62, 32, '#D6E4F5', '32×32×32'), ('Pool', 16 * 0.62 + 2, 32, '#EEEEEE', '16×16×32'),
          ('Conv 64', 16 * 0.62 + 2, 64, '#A9C5EA', '16×16×64'), ('Pool', 8 * 0.62 + 3, 64, '#EEEEEE', '8×8×64'),
          ('Conv 128', 8 * 0.62 + 3, 128, '#6E93C6', '8×8×128'), ('Pool', 4 * 0.62 + 4, 128, '#EEEEEE', '4×4×128')]
prev = 11.5
for i, (name, side, ch, fc, dim) in enumerate(layers):
    xc = 20 + i * 10.2
    a, b = slab(xc, side, ch, fc); arrow(prev + 0.4, a - 0.3); prev = b
    below(xc, name); above(xc, dim)
# Dense 128 → 출력
xd = 20 + 6 * 10.2 + 1.5
arrow(prev + 0.4, xd - 0.9)
ax.add_patch(Rectangle((xd - 0.8, CY - 8), 1.6, 16, fc='#2E5C99', ec='black', lw=0.8))
below(xd, 'Dense 128'); above(xd, 'Dropout 0.5')
xo = xd + 11
arrow(xd + 1.2, xo - 1.0)
ax.add_patch(Rectangle((xo - 0.9, CY - 0.9), 1.8, 1.8, fc='#8E44AD', ec='black', lw=0.8))
below(xo, '감음 확률')
arrow(xo + 1.3, 101.2)
ax.add_patch(Rectangle((101.4, CY - 4.2), 12, 8.4, fill=False, ec='black', lw=0.9))
ax.text(107.4, CY, '깜빡임\n상태 머신', ha='center', va='center', fontsize=10.5, color=M.DARK)
fig.savefig(M.OUT / 'cnn_architecture.png', dpi=200, bbox_inches='tight', pad_inches=0.05)
