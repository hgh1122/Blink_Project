# ---------- 블록 1: import ----------
import argparse
from pathlib import Path
import numpy as np
import cv2 as cv
import matplotlib.pyplot as plt
from src.face_eye import FaceEyeDetector
from src.openness import openness
from src.blink import BlinkDetector


# ---------- 블록 2: 명령행 인자 ----------
def parse_args():
    p = argparse.ArgumentParser(description="공개 데이터 정답(.tag)과 깜빡임 검출 결과 비교")
    p.add_argument("--video", default="data/talking_face/talkingFace/talking.avi")
    p.add_argument("--fps", type=float, default=25.0,
                   help="실제 fps (talking.avi=25, Eyeblink8=30)")
    p.add_argument("--k_close", type=float, default=0.75)
    p.add_argument("--k_open", type=float, default=0.85)
    p.add_argument("--max_close", type=float, default=0.5, help="최대 닫힘 시간(초)")
    p.add_argument("--recompute", action="store_true", help="EAR 캐시를 무시하고 다시 계산")
    return p.parse_args()


# ---------- 블록 3: 정답 읽기 (.tag) ----------
def load_tag(tag_path):
    """.tag → 정답 깜빡임 구간 리스트 [(시작 프레임, 끝 프레임), ...]
    줄 형식: frameID:blinkID:... / blinkID = -1 이면 깜빡임 아님, 같은 ID 가 이어지면 1회"""
    lines = Path(tag_path).read_text(encoding="utf-8", errors="replace").splitlines()
    start_idx = lines.index("#start") + 1           # "#start" 다음 줄부터 데이터
    blinks = {}                                     # blinkID → [첫 프레임, 마지막 프레임]
    for line in lines[start_idx:]:
        line = line.strip()
        if not line or line.startswith("#"):        # 빈 줄, "#end" 건너뜀
            continue
        fields = line.split(":")
        frame, blink_id = int(fields[0]), int(fields[1])
        if blink_id == -1:
            continue
        if blink_id not in blinks:
            blinks[blink_id] = [frame, frame]       # 처음 나온 ID: 시작=끝=현재 프레임
        else:
            blinks[blink_id][1] = frame             # 이어지는 프레임: 끝만 늘림
    return sorted((s, e) for s, e in blinks.values())


# ---------- 블록 4: 프레임별 EAR (한 번 계산하면 캐시에 저장) ----------
def compute_ears(video_path, fps, recompute=False):
    cache = Path("outputs/ear_cache") / (Path(video_path).stem + ".npy")
    if cache.exists() and not recompute:
        return np.load(cache)                       # 두 번째부터는 1초 안에 끝남

    cap = cv.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise SystemExit(f"영상을 열 수 없음: {video_path}")
    det = FaceEyeDetector()
    ears = []
    n = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        out = det.detect(frame, int(n * 1000 / fps))
        ears.append(openness(out)[2] if out is not None else np.nan)
        n += 1
        if n % 1000 == 0:
            print(f"  EAR 계산 중... {n} 프레임")
    det.close()
    cap.release()

    ears = np.array(ears, dtype=np.float32)
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.save(cache, ears)
    return ears


# ---------- 블록 5: EAR 배열 → 검출 구간 ----------
def detect_blinks(ears, fps, k_close, k_open, max_close):
    bd = BlinkDetector(fps, k_close=k_close, k_open=k_open, max_close_sec=max_close)
    for n, e in enumerate(ears):
        bd.update(n, float(e))
    return [(ev["start"], ev["end"]) for ev in bd.events], bd



# ---------- 블록 6: 정답 ↔ 검출 매칭 ----------
def overlaps(a, b):
    """두 구간 (시작, 끝) 이 한 프레임이라도 겹치면 True"""
    return a[0] <= b[1] and b[0] <= a[1]

def match_events(gt, det):
    """gt, det: [(시작, 끝), ...] 시간순
    → (맞힌 쌍 리스트, 놓친 정답 리스트, 잘못 잡은 검출 리스트)
    정답 1개에는 검출 1개만 짝지음 (한 깜빡임을 두 번 잡으면 하나는 잘못 잡은 것)"""
    used = [False] * len(det)
    pairs, missed = [], []
    for g in gt:
        found = -1
        for j, d in enumerate(det):
            if not used[j] and overlaps(g, d):
                found = j
                break
        if found >= 0:
            used[found] = True
            pairs.append((g, det[found]))
        else:
            missed.append(g)
    false_alarms = [d for j, d in enumerate(det) if not used[j]]
    return pairs, missed, false_alarms


# ---------- 블록 7: 실행, 지표 출력, 그래프 ----------
def main():
    args = parse_args()
    video = Path(args.video)
    gt = load_tag(video.with_suffix(".tag"))
    ears = compute_ears(video, args.fps, args.recompute)
    det, bd = detect_blinks(ears, args.fps, args.k_close, args.k_open, args.max_close)
    pairs, missed, false_alarms = match_events(gt, det)

    tp, fn, fp = len(pairs), len(missed), len(false_alarms)
    precision = tp / (tp + fp) if tp + fp > 0 else 0.0
    recall = tp / (tp + fn) if tp + fn > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall > 0 else 0.0
    minutes = len(ears) / args.fps / 60
    print(f"\n영상: {video.name} | {len(ears)} 프레임, {minutes:.2f}분 | "
          f"설정 close {args.k_close} / open {args.k_open} / 최대 {args.max_close}s")
    print(f"정답 {len(gt)} | 검출 {len(det)} | 맞힘(TP) {tp} | 놓침(FN) {fn} | 잘못 잡음(FP) {fp}")
    print(f"정밀도 {precision:.3f} | 재현율 {recall:.3f} | F1 {f1:.3f}")
    print(f"분당 횟수: 정답 {len(gt) / minutes:.1f} | 검출 {len(det) / minutes:.1f} | "
          f"길어서 버림 {bd.n_long} | 얼굴 놓쳐 취소 {bd.n_lost}")
    for s, e in missed:
        print(f"  놓침: {s / args.fps:6.2f}s (프레임 {s}~{e}, {e - s + 1}프레임) "
              f"구간 최소 EAR {np.nanmin(ears[s:e + 1]):.3f}")
    for s, e in false_alarms:
        print(f"  잘못 잡음: {s / args.fps:6.2f}s (프레임 {s}~{e})")

    t = np.arange(len(ears)) / args.fps
    plt.figure(figsize=(14, 3.5))
    plt.plot(t, ears, lw=0.7, color="tab:blue", label="EAR")
    for i, (s, e) in enumerate(gt):                 # 정답: 초록 띠 (위쪽 절반)
        plt.axvspan(s / args.fps, (e + 1) / args.fps, ymin=0.5, ymax=1.0,
                    color="green", alpha=0.3, label="ground truth" if i == 0 else None)
    for i, (s, e) in enumerate(det):                # 검출: 빨간 띠 (아래쪽 절반)
        plt.axvspan(s / args.fps, (e + 1) / args.fps, ymin=0.0, ymax=0.5,
                    color="red", alpha=0.3, label="detected" if i == 0 else None)
    for s, e in missed:                             # 놓친 정답 위치에 x 표시
        plt.plot((s + e) / 2 / args.fps, 0.36, "kx", ms=8)
    plt.xlabel("time (s)")
    plt.ylabel("EAR")
    plt.ylim(0, 0.38)
    plt.title(f"{video.name}  P {precision:.2f}  R {recall:.2f}  F1 {f1:.2f}  (x = missed)")
    plt.legend(loc="lower right")
    out = Path("outputs") / f"eval_{video.stem}.png"
    plt.savefig(out, dpi=120, bbox_inches="tight")
    print(f"그래프 저장: {out}")
    plt.show()


if __name__ == "__main__":
    main()