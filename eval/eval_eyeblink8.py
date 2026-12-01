# ---------- 블록 1: import, 설정 ----------
import argparse
import csv
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from eval.eval_dataset import load_tag, compute_ears, detect_blinks, match_events
from eval.sweep import scores

DATA_DIR = Path("data/eyeblink8/eyeblink8")
SETTINGS = {                                        # 이름: (k_close, k_open, max_close 초)
    "v1": (0.75, 0.85, 0.5),
    "v2": (0.75, 0.80, 0.7),
}


# ---------- 블록 2: 영상별 실제 fps, 정답이 붙은 범위 ----------
def real_fps(txt_path):
    """.txt 의 '프레임번호 시각(초)' 줄들 → 평균 fps
    Eyeblink8 은 웹캠 녹화라 프레임 간격이 일정하지 않음 → 전체 시간으로 평균"""
    times = [float(line.split()[1])
             for line in Path(txt_path).read_text().splitlines() if line.strip()]
    return (len(times) - 1) / (times[-1] - times[0])


def tag_range(tag_path):
    """.tag 에 라벨이 붙은 첫 프레임, 마지막 프레임 (영상 앞뒤 일부는 라벨이 없음)"""
    lines = Path(tag_path).read_text(encoding="utf-8", errors="replace").splitlines()
    start_idx = lines.index("#start") + 1
    frames = [int(line.split(":")[0]) for line in lines[start_idx:]
              if line.strip() and not line.startswith("#")]
    return frames[0], frames[-1]


def in_range(intervals, first, last):
    """라벨 범위 밖에서 잡은 검출은 정답이 없으니 평가에서 뺌"""
    return [(s, e) for s, e in intervals if first <= s and e <= last]


# ---------- 블록 3: 실행 ----------
def main():
    p = argparse.ArgumentParser(description="Eyeblink8 8개 영상으로 v1/v2 검증")
    p.add_argument("--recompute", action="store_true")
    args = p.parse_args()

    videos = sorted(DATA_DIR.glob("*/*.avi"), key=lambda v: int(v.parent.name))
    if not videos:
        raise SystemExit(f"영상이 없음: {DATA_DIR} (plan.md 2-2절대로 데이터 받기)")

    rows = []
    totals = {name: [0, 0, 0] for name in SETTINGS}  # 이름 → [tp, fn, fp] 누적
    for video in videos:
        fps = real_fps(video.with_suffix(".txt"))
        gt = load_tag(video.with_suffix(".tag"))
        first, last = tag_range(video.with_suffix(".tag"))
        print(f"[{video.parent.name}] {video.name} | {fps:.2f} fps | 정답 {len(gt)}")
        ears = compute_ears(video, fps, args.recompute)   # 처음 한 번만 오래 걸림
        nan_pct = np.isnan(ears).mean() * 100

        for name, (k_close, k_open, max_close) in SETTINGS.items():
            det, bd = detect_blinks(ears, fps, k_close, k_open, max_close)
            det = in_range(det, first, last)
            pairs, missed, false_alarms = match_events(gt, det)
            tp, fn, fp = len(pairs), len(missed), len(false_alarms)
            totals[name][0] += tp
            totals[name][1] += fn
            totals[name][2] += fp
            pr, rc, f1 = scores(tp, fn, fp)
            rows.append({"video": video.parent.name, "setting": name, "gt": len(gt),
                         "tp": tp, "fn": fn, "fp": fp, "precision": round(pr, 3),
                         "recall": round(rc, 3), "f1": round(f1, 3),
                         "face_lost_pct": round(nan_pct, 1)})

    # ---------- 블록 4: 표 출력, CSV, 그래프 ----------
    print(f"\n{'영상':>4} {'정답':>5} | " +
          " | ".join(f"{n}: 맞힘/놓침/잘못  P     R    " for n in SETTINGS) + "| 얼굴 놓침%")
    for video in videos:
        sel = [r for r in rows if r["video"] == video.parent.name]
        cells = " | ".join(f"{r['tp']:>4}/{r['fn']:>3}/{r['fp']:>3}  {r['precision']:.2f} {r['recall']:.2f}"
                           for r in sel)
        print(f"{sel[0]['video']:>4} {sel[0]['gt']:>5} |   {cells} | {sel[0]['face_lost_pct']:>5}")
    for name, (tp, fn, fp) in totals.items():
        pr, rc, f1 = scores(tp, fn, fp)
        print(f"전체 {name}: 맞힘 {tp} / 놓침 {fn} / 잘못 잡음 {fp} → "
              f"정밀도 {pr:.3f} | 재현율 {rc:.3f} | F1 {f1:.3f}")

    out_dir = Path("outputs")
    out_dir.mkdir(exist_ok=True)
    with open(out_dir / "eval_eyeblink8.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    names = [v.parent.name for v in videos] + ["all"]
    x = np.arange(len(names))
    plt.figure(figsize=(11, 3.8))
    for i, name in enumerate(SETTINGS):
        f1s = [r["f1"] for r in rows if r["setting"] == name]
        f1s.append(round(scores(*totals[name])[2], 3))
        plt.bar(x + (i - 0.5) * 0.38, f1s, width=0.38, label=name)
    plt.xticks(x, names)
    plt.xlabel("Eyeblink8 video")
    plt.ylabel("F1")
    plt.ylim(0, 1.05)
    plt.title("Eyeblink8: v1 vs v2 (F1 per video)")
    plt.legend()
    plt.grid(axis="y", alpha=0.3)
    plt.savefig(out_dir / "eval_eyeblink8.png", dpi=120, bbox_inches="tight")
    print(f"저장: {out_dir / 'eval_eyeblink8.csv'}, {out_dir / 'eval_eyeblink8.png'}")
    plt.show()


if __name__ == "__main__":
    main()