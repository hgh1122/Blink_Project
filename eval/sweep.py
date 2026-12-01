# ---------- 블록 1: import ----------
import argparse
import csv
from pathlib import Path
import matplotlib.pyplot as plt
from eval.eval_dataset import load_tag, compute_ears, detect_blinks, match_events

K_OPENS = [0.70, 0.75, 0.80, 0.85, 0.90]           # 열림 복귀 비율 후보
MAX_CLOSES = [0.5, 0.7, 1.0, 1.5, 2.5]              # 최대 닫힘 시간(초) 후보


# ---------- 블록 2: 명령행 인자 ----------
def parse_args():
    p = argparse.ArgumentParser(description="k_open × max_close 조합별 정밀도·재현율")
    p.add_argument("--video", default="data/talking_face/talkingFace/talking.avi")
    p.add_argument("--fps", type=float, default=25.0)
    p.add_argument("--k_close", type=float, default=0.75, help="닫힘 진입 비율 (고정)")
    return p.parse_args()



# ---------- 블록 3: 지표 계산, 조합 전체 실행 ----------
def scores(tp, fn, fp):
    """맞힘·놓침·잘못 잡음 개수 → (정밀도, 재현율, F1)"""
    precision = tp / (tp + fp) if tp + fp > 0 else 0.0
    recall = tp / (tp + fn) if tp + fn > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall > 0 else 0.0
    return precision, recall, f1


def run_sweep(gt, ears, fps, k_close):
    """모든 (k_open, max_close) 조합을 실행 → 결과 dict 리스트"""
    rows = []
    for k_open in K_OPENS:
        for max_close in MAX_CLOSES:
            det, bd = detect_blinks(ears, fps, k_close, k_open, max_close)
            pairs, missed, false_alarms = match_events(gt, det)
            tp, fn, fp = len(pairs), len(missed), len(false_alarms)
            p, r, f1 = scores(tp, fn, fp)
            rows.append({"k_open": k_open, "max_close": max_close,
                         "tp": tp, "fn": fn, "fp": fp,
                         "precision": round(p, 3), "recall": round(r, 3), "f1": round(f1, 3)})
    return rows


# ---------- 블록 4: 표 출력, CSV, 그래프 ----------
def main():
    args = parse_args()
    video = Path(args.video)
    gt = load_tag(video.with_suffix(".tag"))
    ears = compute_ears(video, args.fps)            # 캐시가 있으면 바로 읽음
    rows = run_sweep(gt, ears, args.fps, args.k_close)

    print(f"\n{video.name} | 정답 {len(gt)} | k_close {args.k_close} 고정 | 칸 = 맞힘/잘못 잡음")
    print("k_open \\ 최대  " + "".join(f"{m:>9}s" for m in MAX_CLOSES))
    for k_open in K_OPENS:
        cells = [f"{r['tp']:>6}/{r['fp']:<3}" for r in rows if r["k_open"] == k_open]
        mark = "  ← 히스테리시스 없음 (k_open ≤ k_close)" if k_open <= args.k_close else ""
        print(f"   {k_open:.2f}       " + "".join(cells) + mark)

    out_dir = Path("outputs")
    out_dir.mkdir(exist_ok=True)
    csv_path = out_dir / f"sweep_{video.stem}.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))
    for k_open in K_OPENS:
        sel = [r for r in rows if r["k_open"] == k_open]
        style = "--" if k_open <= args.k_close else "-o"
        ax1.plot(MAX_CLOSES, [r["recall"] for r in sel], style, label=f"k_open {k_open}")
        ax2.plot(MAX_CLOSES, [r["fp"] for r in sel], style, label=f"k_open {k_open}")
    ax1.set_xlabel("max close (s)")
    ax1.set_ylabel("recall")
    ax1.set_title(f"recall (k_close {args.k_close})")
    ax1.grid(alpha=0.3)
    ax2.set_xlabel("max close (s)")
    ax2.set_ylabel("false alarms")
    ax2.set_title("false alarms (FP)")
    ax2.grid(alpha=0.3)
    ax2.legend()
    png_path = out_dir / f"sweep_{video.stem}.png"
    plt.savefig(png_path, dpi=120, bbox_inches="tight")
    print(f"저장: {csv_path}, {png_path}")
    plt.show()


if __name__ == "__main__":
    main()