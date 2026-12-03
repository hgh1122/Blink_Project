"""GRID 클립 반자동 라벨링: 검출 후보를 미리 채워 두고 사람이 영상을 보며 고친다.
실행: uv run python -m eval.label_grid s1"""
# ---------- 블록 1: import, 설정 ----------
import argparse
import json
from pathlib import Path
import numpy as np
import cv2 as cv
from src.blink import BlinkDetector

RAW = Path("data/grid/raw")
CACHE = Path("outputs/ear_cache/grid")
LABELS = Path("labels/grid")                 # 직접 만든 라벨 → 커밋 대상 (data/ 아님)
FPS = 25.0
CAND = dict(k_close=0.75, k_open=0.80, max_close_sec=1.5)   # v2 임계값 + 긴 닫힘도 후보로
S = 2                                        # 영상 확대 배율 (360x288 → 720x576)
PLOT_H = 160                                 # 아래 EAR 그래프 높이(px)


# ---------- 블록 2: 후보 만들기 ----------
def candidates(ears, base):
    bd = BlinkDetector(FPS, fixed_base=base, **CAND)
    for n, e in enumerate(ears):
        bd.update(n, float(e))
    return [[ev["start"], ev["end"]] for ev in bd.events]   # json 저장용 리스트


# ---------- 블록 3: 클립 프레임 읽기 ----------
def read_frames(talker, clip):
    cap = cv.VideoCapture(str(RAW / talker / talker / f"{clip}.mpg"))
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    cap.release()
    return frames                             # 75장, 각 (288, 360, 3) uint8


# ---------- 블록 4: 화면 그리기 (위: 영상, 아래: EAR 그래프) ----------
def draw(frame, ears, base, labels, cur, mark, title):
    img = cv.resize(frame, None, fx=S, fy=S)
    w = img.shape[1]
    plot = np.full((PLOT_H, w, 3), 255, np.uint8)            # 흰 바탕
    n = len(ears)

    def px(i, v=0.0):                                        # (프레임, EAR) → 그래프 좌표
        x = int(10 + i * (w - 20) / (n - 1))
        y = int(PLOT_H - 10 - v / 0.45 * (PLOT_H - 20))      # EAR 0~0.45 를 세로로
        return x, y

    for s, e in labels:                                      # 라벨 구간 = 연두 띠
        cv.rectangle(plot, (px(s)[0], 0), (px(e)[0], PLOT_H), (170, 255, 170), -1)
    for k, color in ((1.0, (160, 160, 160)), (CAND["k_close"], (0, 0, 255))):
        y = px(0, base * k)[1]                               # 회색 = 기준값, 빨강 = 닫힘 임계값
        cv.line(plot, (0, y), (w, y), color, 1)
    pts = np.array([px(i, v) for i, v in enumerate(np.nan_to_num(ears))], np.int32)
    cv.polylines(plot, [pts], False, (255, 0, 0), 2)         # 파랑 = EAR
    cv.line(plot, (px(cur)[0], 0), (px(cur)[0], PLOT_H), (0, 0, 0), 1)       # 검정 = 현재
    if mark is not None:
        cv.line(plot, (px(mark)[0], 0), (px(mark)[0], PLOT_H), (0, 140, 255), 2)  # 주황 = 시작 표시

    inside = any(s <= cur <= e for s, e in labels)
    text = f"{title}  frame {cur}/{n - 1}  EAR {ears[cur]:.3f}" + ("  BLINK" if inside else "")
    cv.putText(img, text, (10, 25), cv.FONT_HERSHEY_SIMPLEX, 0.6,
               (0, 0, 255) if inside else (0, 255, 0), 2)
    return np.vstack([img, plot])                            # 세로로 붙임 (가로 크기 같아야 함)


# ---------- 블록 5: 클립 1개 라벨링 (키 입력 루프) ----------
HELP = "a/d frame | space play | n next | x delete | s mark start/end | enter next clip | b back | q quit"


def label_clip(talker, clip, ears, base, labels, title):
    frames = read_frames(talker, clip)
    n = min(len(frames), len(ears))
    cur, mark, play = 0, None, False
    while True:
        cv.imshow("label", draw(frames[cur], ears[:n], base, labels, cur, mark, title))
        key = cv.waitKey(80 if play else 0) & 0xFF            # 재생 중엔 80ms 후 자동 진행
        if play:
            if key == 255:                                   # 키 없음(-1 & 0xFF) → 다음 프레임
                cur = (cur + 1) % n
                continue
            play = False                                     # 아무 키나 누르면 멈춤
            if key == ord(" "):
                continue
        if key == ord("d"):
            cur = min(cur + 1, n - 1)
        elif key == ord("a"):
            cur = max(cur - 1, 0)
        elif key == ord(" "):
            play = True
        elif key == ord("n"):                                # 다음 라벨 시작으로 점프
            starts = [s for s, e in labels if s > cur]
            cur = min(starts) if starts else cur
        elif key == ord("x"):                                # 현재 프레임이 든 라벨 삭제
            labels[:] = [[s, e] for s, e in labels if not (s <= cur <= e)]
        elif key == ord("s"):                                # 첫 s = 시작, 두 번째 s = 끝
            if mark is None:
                mark = cur
            else:
                labels.append(sorted([mark, cur]))
                labels.sort()
                mark = None
        elif key == 13:                                      # Enter
            return "next"
        elif key == ord("b"):
            return "back"
        elif key in (ord("q"), 27):                          # q 또는 Esc
            return "quit"


# ---------- 블록 6: 화자 1명 전체 ----------
def main():
    p = argparse.ArgumentParser()
    p.add_argument("talker")                                 # 예: s1
    t = p.parse_args().talker

    evals = np.load(CACHE / f"{t}_eval.npz")
    calib = np.load(CACHE / f"{t}_calib.npz")
    base = float(np.nanmedian(np.concatenate([calib[k] for k in calib.files])))
    out = LABELS / f"{t}.json"
    data = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}

    clips = list(evals.files)
    todo = [k for k, c in enumerate(clips) if c not in data]
    i = todo[0] if todo else 0                               # 이어서 하기 (다 했으면 처음부터 검토)
    print(HELP)
    while 0 <= i < len(clips):
        c = clips[i]
        ears = evals[c]
        labels = data[c] if c in data else candidates(ears, base)
        r = label_clip(t, c, ears, base, labels, f"{t} {c} ({i + 1}/{len(clips)})")
        if r == "quit":                                      # 지금 클립은 저장하지 않음
            break
        data[c] = labels
        LABELS.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, indent=1), encoding="utf-8")   # 클립마다 바로 저장
        i = i + 1 if r == "next" else max(i - 1, 0)
    cv.destroyAllWindows()
    print(f"{t}: {len(data)}/{len(clips)} 클립 완료, 깜빡임 {sum(len(v) for v in data.values())}회")


if __name__ == "__main__":
    main()