"""발표 슬라이드용 그림 (한글 라벨, 큰 글씨, 슬라이드 색). 저장소 루트에서 실행:
    python docs/figures/slides_ko/make_slide_figs.py
결과: docs/figures/slides_ko/*.png
"""
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.blink import BlinkDetector

OUT = Path(__file__).parent
CACHE = ROOT / "outputs/ear_cache/grid"
LAB = ROOT / "labels/grid"
OLD = ROOT / "docs/figures/slides"

# 슬라이드와 같은 색
ORANGE, BLUE, PURPLE, TEAL = "#E8A33D", "#4FA3E0", "#C77DDB", "#3FA796"
DARK, GRAY, LIGHT = "#262626", "#707070", "#DDDDDD"

for name in ("Malgun Gothic", "Noto Sans CJK KR", "Noto Sans CJK JP"):
    if any(name == f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams.update({"font.size": 15, "axes.edgecolor": GRAY, "axes.labelcolor": DARK,
                     "xtick.color": GRAY, "ytick.color": GRAY, "axes.unicode_minus": False})
FPS = 25.0
V2 = {"k_close": 0.75, "k_open": 0.80, "max_close_sec": 0.7}
V3 = {**V2, "min_speed": 1.5}
V4 = {**V3, "split_rise": 0.25}


def base_of(t):
    c = np.load(CACHE / f"{t}_calib.npz")
    return float(np.nanmedian(np.concatenate([c[k] for k in c.files])))


def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# ---------- 1. 깊이 분포 (핵심 알고리즘) ----------
def fig_depth():
    talkers = [p.stem for p in sorted(LAB.glob("*.json")) if (CACHE / f"{p.stem}_eval.npz").exists()]
    full, part = [], []
    for t in talkers:
        base = base_of(t)
        ear = np.load(CACHE / f"{t}_eval.npz")
        lab = json.load(open(LAB / f"{t}.json"))
        for clip, blinks in lab.items():
            if clip not in ear.files:
                continue
            e = ear[clip]
            for s, en, inc in blinks:
                seg = e[s:en + 1]
                if np.all(np.isnan(seg)):
                    continue
                d = float(np.nanmin(seg) / base)
                (part if inc else full).append(d)
    rng = np.random.default_rng(0)
    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    ax.axvspan(0, 0.35, color=BLUE, alpha=0.07)
    ax.axvspan(0.35, 0.8, color=ORANGE, alpha=0.08)
    ax.scatter(full, 1 + rng.uniform(-0.18, 0.18, len(full)), s=34, color=BLUE, alpha=0.8, lw=0)
    ax.scatter(part, 0 + rng.uniform(-0.18, 0.18, len(part)), s=46, color=ORANGE, alpha=0.95, lw=0)
    ax.axvline(0.35, color=DARK, ls="--", lw=1.6)
    ax.text(0.36, 1.47, "기준 35%", color=DARK, fontsize=16, fontweight="bold", va="center")
    ax.set_yticks([1, 0], [f"완전히 감음\n({len(full)}회)", f"불완전\n({len(part)}회)"], fontsize=16)
    ax.set_ylim(-0.6, 1.65)
    ax.set_xlim(0, 0.8)
    ax.set_xlabel("깊이 = 깜빡임 중 최소 EAR ÷ 평소 EAR", fontsize=16)
    ax.tick_params(axis="y", length=0)
    clean(ax)
    ax.spines["left"].set_visible(False)
    fig.tight_layout()
    POS["depth"] = list(ax.get_position().bounds)
    fig.savefig(OUT / "depth_distribution.png", dpi=200)
    plt.close(fig)
    print("depth", len(full), len(part), "talkers", talkers)


# ---------- 2. 연속 깜빡임 전·후 ----------
def run(e, base, params):
    bd = BlinkDetector(FPS, fixed_base=base, **params)
    ev = []
    for n, x in enumerate(e):
        r = bd.update(n, x)
        if r is not None:
            ev.append(r)
    return ev


def fig_burst():
    base = base_of("s1")
    e = np.load(CACHE / "s1_eval.npz")["bgin3a"]
    t = np.arange(len(e)) / FPS
    r = e / base
    lo, hi = 0.9, 2.3
    fig, axes = plt.subplots(2, 1, figsize=(6.6, 4.6), sharex=True)
    cols = ["#2E5C99", "#6E93C6", "#8FADD1"]   # 슬라이드(처음 템플릿) 파랑 계열
    for ax, params, title in [(axes[0], V3, "고치기 전 (v3)"), (axes[1], V4, "고친 뒤 (v4)")]:
        ev = run(e, base, params)
        ax.plot(t, r, color=DARK, lw=2)
        ax.axhline(0.75, color=GRAY, ls=":", lw=1.2)
        ax.set_ylim(-0.05, 1.15)
        ax.set_xlim(lo, hi)
        ax.set_ylabel("EAR ÷ 평소", fontsize=14)
        clean(ax)
        ax.set_title(title, loc="left", fontsize=16, fontweight="bold", color=DARK)
        if params is V3:
            # v3: 1.28~2.08초가 한 번의 긴 감음 → 0.7초 넘어 버려짐
            ax.axvspan(1.28, 2.08, color=GRAY, alpha=0.15)
            ax.text(1.62, 0.92, "긴 감음 1번(0.8초)으로 보고 버림 → 0회",
                    ha="center", fontsize=12.5, color=DARK)
        else:
            inbox = [x for x in ev if lo <= x["start"] / FPS <= hi]
            for k, x in enumerate(inbox):
                ax.axvspan(x["start"] / FPS, (x["end"] + 1) / FPS, color=cols[k % 3], alpha=0.25)
                ax.text((x["start"] + x["end"] + 1) / 2 / FPS, 0.92, f"{k + 1}회", ha="center",
                        fontsize=16, fontweight="bold", color=cols[k % 3])
            print("burst v4 events in window", len(inbox))
    axes[1].set_xlabel("시간 (초)", fontsize=14)
    fig.tight_layout()
    POS["burst"] = [list(a.get_position().bounds) for a in axes]
    fig.savefig(OUT / "burst_plot.png", dpi=200)
    plt.close(fig)
    # 위쪽 얼굴 사진 줄은 예전 그림에서 그대로 잘라 씀 (영상 프레임)
    old = Image.open(OLD / "burst_before_after.png")
    strip = old.crop((0, 0, old.width, 175))
    strip.save(OUT / "burst_strip.png")


# ---------- 3. 사람별 깊이 ----------
def fig_person():
    old = Image.open(OLD / "per_person_threshold.png").convert("RGB")
    xs = [(21, 380), (401, 760), (781, 1139), (1160, 1519)]
    rows = [(150, 327), (378, 556)]
    titles = ["s7  완전히 감음", "s9 (안경)  완전히 감음", "s9  불완전", "s2  불완전"]
    vals = [0.10, 0.33, 0.44, 0.46]
    fig, axes = plt.subplots(2, 4, figsize=(12, 4.6))
    fig.subplots_adjust(left=0.08, right=0.995, top=0.9, bottom=0.01, hspace=0.32, wspace=0.06)
    for c, (x0, x1) in enumerate(xs):
        for rr, (y0, y1) in enumerate(rows):
            ax = axes[rr, c]
            ax.imshow(np.asarray(old.crop((x0, y0, x1, y1))))
            ax.set_xticks([]); ax.set_yticks([])
            for s in ax.spines.values():
                s.set_visible(False)
        col = BLUE if vals[c] < 0.35 else ORANGE
        axes[0, c].set_title(titles[c], fontsize=16, color=DARK, pad=8)
        axes[1, c].set_title(f"깊이 {vals[c]:.2f}", fontsize=19, fontweight="bold", color=col, pad=6)
    axes[0, 0].set_ylabel("뜸", fontsize=16, rotation=0, labelpad=26, va="center")
    axes[1, 0].set_ylabel("가장\n감았을 때", fontsize=15, rotation=0, labelpad=36, va="center")
    POS["person"] = [list(axes[r, c].get_position().bounds) for r in range(2) for c in range(4)]
    fig.savefig(OUT / "person_depth.png", dpi=200)
    plt.close(fig)


POS = {}

if __name__ == "__main__":
    fig_depth()
    fig_burst()
    fig_person()
    json.dump(POS, open(OUT / "positions.json", "w"), indent=1)   # 슬라이드에서 번호 마커 위치 계산용 (그림 안 비율)
