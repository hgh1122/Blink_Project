# ---------- 블록 1: import, 설정 ----------
import argparse
import time
from pathlib import Path
import numpy as np
import cv2 as cv
import matplotlib.pyplot as plt
from src.face_eye import FaceEyeDetector
from src.openness import openness
from src.blink import BlinkDetector                                        # NEW
from src.stats import BlinkStats
from src.alert import RestAlert                                            # NEW: D4 휴식 알림
from src.ui import Dashboard, draw_face                                    # NEW: 화면 패널·그물망

# 깜빡임 판정 설정 v4 = v2 + 닫힘 속도 필터(v3) + 연속 깜빡임 분할 (근거: docs/results.md 1-1 ~ 1-6)
BLINK_PARAMS = {"k_close": 0.75, "k_open": 0.80, "max_close_sec": 0.7, "min_speed": 1.5,
                "split_rise": 0.25}                 # v4: 연속 깜빡임 나누기 (results.md 1-6)


# ---------- 블록 2: 명령행 인자 ----------
def parse_args():
    p = argparse.ArgumentParser(description="눈 깜빡임 모니터")
    p.add_argument("--source", default=None,
                   help="0=웹캠, 1·2=다른 카메라 번호, 그 외=영상 파일 경로. "
                        "안 주면 실행할 때 터미널에서 물어봄")
    p.add_argument("--backend", default="auto", choices=["auto", "dshow", "msmf"],
                   help="웹캠 여는 방식 (Windows). 안 열리면 msmf 또는 dshow 로 바꿔 보기")
    p.add_argument("--record", default="",
                   help="웹캠 원본(표시 없이)을 영상으로 저장 + b 키로 누른 깜빡임 시각을 .csv 로 저장. "
                        "예: samples/me_1min.mp4")
    p.add_argument("--show", action=argparse.BooleanOptionalAction, default=True,
                   help="화면에 표시 (기본 켬). 화면 없는 서버에서는 --no-show")
    p.add_argument("--fps", type=float, default=0,
                   help="fps 직접 지정 (0=자동 측정). 파일 정보가 틀린 영상만 지정. talking.avi 는 25")
    p.add_argument("--delay", type=int, default=1,
                   help="프레임 사이 대기 ms (1=최대속도, 0=원래 속도 자동, 40=25fps 원래 속도, 200=느리게)")
    p.add_argument("--plot", action="store_true",
                   help="끝나면 EAR 그래프 저장·표시")
    p.add_argument("--save", default="", help="화면(패널 포함)을 영상 파일로 저장. 예: outputs/demo.mp4")
    p.add_argument("--alert_window", type=float, default=300,
                   help="휴식 알림 판단 구간(초). 기본 300 = 5분, 짧은 영상 시연은 60")
    p.add_argument("--mesh", action="store_true", help="얼굴 그물망(478점) 켜고 시작 (m 키로 전환)")
    return p.parse_args()


# ---------- 블록 3: 입력 열기 ----------
BACKENDS = {"auto": cv.CAP_ANY, "dshow": cv.CAP_DSHOW, "msmf": cv.CAP_MSMF}
VIDEO_EXT = {".mp4", ".avi", ".mpg", ".mpeg", ".mov", ".mkv", ".wmv"}


def ask(prompt, default=""):
    """터미널에서 한 줄 입력 (그냥 Enter 면 기본값)"""
    ans = input(f"{prompt} [{default}]: ").strip().strip('"')   # 탐색기에서 복사한 "경로" 따옴표 제거
    return ans or default


def choose_source():
    """--source 가 없을 때: 웹캠 / 영상 선택 → 영상이면 폴더를 받아 그 안의 영상 목록에서 고르기"""
    print("\n입력을 고르세요")
    print("  1) 웹캠")
    print("  2) 영상 파일")
    while True:
        kind = ask("번호", "1")
        if kind in ("1", "2"):
            break
        print("  1 또는 2 를 입력하세요")
    if kind == "1":
        return ask("카메라 번호 (내장 웹캠은 보통 0)", "0")

    while True:
        folder = Path(ask("영상이 있는 폴더 또는 영상 파일 경로", "samples"))
        if folder.is_file():                                       # 파일을 바로 넣었으면 그대로 사용
            return str(folder)
        if not folder.is_dir():
            print(f"  폴더가 없음: {folder.resolve()}")
            continue
        videos = sorted(p for p in folder.rglob("*") if p.suffix.lower() in VIDEO_EXT)   # 하위 폴더까지
        if not videos:
            print(f"  영상이 없음: {folder.resolve()} (확장자 {', '.join(sorted(VIDEO_EXT))})")
            continue
        break
    print(f"\n찾은 영상 {len(videos)}개")
    for i, v in enumerate(videos, start=1):
        print(f"  {i:>3}) {v.relative_to(folder)}  ({v.stat().st_size / 1e6:.1f} MB)")
    while True:
        k = ask("번호", "1")
        if k.isdigit() and 1 <= int(k) <= len(videos):
            return str(videos[int(k) - 1])
        print(f"  1 ~ {len(videos)} 사이 번호를 입력하세요")


def open_source(source, backend="auto"):
    if source.isdigit():                            # "0" 같은 숫자 문자열 → 웹캠 번호
        cap = cv.VideoCapture(int(source), BACKENDS[backend])
        if not cap.isOpened() and backend == "auto":
            for name in ("msmf", "dshow"):          # 기본 방식이 안 되면 나머지를 차례로 시도
                cap = cv.VideoCapture(int(source), BACKENDS[name])
                if cap.isOpened():
                    print(f"웹캠을 {name} 방식으로 열었음")
                    break
    else:                                           # 그 외 → 영상 파일 경로
        cap = cv.VideoCapture(source)
    if not cap.isOpened():
        raise SystemExit(f"입력을 열 수 없음: {source} (웹캠이면 --backend msmf 또는 dshow, "
                         f"다른 번호 --source 1 시도)")
    return cap


def measure_fps(cap, live, n=60):
    """실제 fps 를 측정한다. 실패하면 0 을 돌려준다.
    - 영상 파일: 앞 n 프레임의 시각(ms)을 읽어 프레임 간격의 중앙값으로 계산 → 처음으로 되감기
      (휴대폰 영상은 fps 가 조금씩 흔들려서 기록값보다 실제 시각이 정확함)
    - 웹캠: n 프레임을 읽는 데 걸린 실제 시간으로 계산 (드라이버가 알려 주는 값은 자주 틀림)
    """
    if live:
        cap.read()                                  # 첫 프레임은 카메라 켜는 시간이 섞여서 버림
        t0 = time.perf_counter()
        got = sum(cap.read()[0] for _ in range(n // 2))   # 웹캠은 약 1초만 (True 는 1로 더해짐)
        dt = time.perf_counter() - t0
        return got / dt if got > 0 and dt > 0 else 0.0
    ts = []
    for _ in range(n):
        if not cap.read()[0]:
            break
        ts.append(cap.get(cv.CAP_PROP_POS_MSEC))    # 이 프레임이 영상에서 나오는 시각(ms)
    cap.set(cv.CAP_PROP_POS_FRAMES, 0)              # 측정에 쓴 프레임을 다시 처음부터 처리하도록 되감기
    d = np.diff(ts)                                 # 이웃 프레임 시각 차이 (len n-1)
    d = d[d > 0]                                    # 시각 정보가 없는 영상은 0 이 나옴 → 제외
    return 1000.0 / float(np.median(d)) if len(d) >= 5 else 0.0


# ---------- 블록 4: 메인 루프 ----------
def main():
    args = parse_args()
    if args.source is None:                         # 인자를 안 주면 터미널에서 고르기
        args.source = choose_source()
        if not args.source.isdigit():
            if args.delay == 1:
                args.delay = 0                      # 0 = 아래에서 영상 fps 에 맞춰 재생 속도 자동 설정
    cap = open_source(args.source, args.backend)
    live = args.source.isdigit()                    # 웹캠이면 실제 시간 기준, 영상 파일이면 프레임 번호 기준
    if live and not args.show:
        print("웹캠은 화면이 있어야 해서 --no-show 를 무시하고 화면을 켭니다")
        args.show = True

    src_fps = cap.get(cv.CAP_PROP_FPS)              # 파일·드라이버에 적힌 값 (틀릴 수 있음)
    n_total = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
    meas_fps = 0.0 if args.fps else measure_fps(cap, live)   # --fps 를 줬으면 측정 생략
    fps = args.fps or meas_fps or src_fps or 30.0   # 0 이 아닌 첫 값: 직접 지정 > 측정 > 기록값 > 30
    how = "직접 지정" if args.fps else ("측정" if meas_fps else "기록값")
    if args.delay == 0:
        args.delay = max(1, int(1000 / fps))        # 원래 속도로 재생 (처리 시간만큼은 더 느려질 수 있음)
    print(f"입력: {args.source} | 기록 fps {src_fps:.1f} | 측정 fps {meas_fps:.1f} "
          f"| 사용 fps {fps:.1f} ({how}) | 총 프레임 {n_total}")

    det = FaceEyeDetector()                         # 모델 로드는 루프 밖에서 한 번만
    bd = BlinkDetector(fps, **BLINK_PARAMS)         # NEW: dict 를 이름=값 인자로 풀어서 전달
    stats = BlinkStats(window_sec=60)               # 화면 표시용: 최근 60초
    alert = RestAlert(window_sec=args.alert_window,                         # NEW: 알림 판단용 (기본 5분)
                      personal_sec=min(120.0, args.alert_window))
    dash = Dashboard(fps)                                                   # NEW: 아래 패널
    mesh = args.mesh
    writer = None
    ears = []                                       # 프레임별 평균 EAR (얼굴 없으면 nan)
    paused = False                                  # 스페이스로 일시정지 토글
    flash_until = -1                                # 이 프레임 번호까지 깜빡임 글자 표시
    flash_kind = 0                                  # 1 완전, 2 불완전
    rec = None                                      # --record: 원본 영상 저장
    marks = []                                      # --record: b 키로 표시한 깜빡임 (프레임, 초)

    n = 0
    t0 = time.perf_counter()
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        idx = n                                     # 이번 프레임 번호 (0부터)
        # 시간: 영상 파일은 프레임 번호 ÷ fps, 웹캠은 실제로 흐른 시간
        # (웹캠은 실제 fps 가 들쭉날쭉해서 프레임 번호로 계산하면 분당 횟수가 틀어짐)
        t_sec = (time.perf_counter() - t0) if live else idx / fps
        ts_ms = int(t_sec * 1000)                   # MediaPipe 는 늘어나는 ms 시각이 필요
        n += 1
        if args.record:
            if rec is None:
                Path(args.record).parent.mkdir(parents=True, exist_ok=True)
                rec = cv.VideoWriter(args.record, cv.VideoWriter_fourcc(*"mp4v"), fps,
                                     (frame.shape[1], frame.shape[0]))
            rec.write(frame)                        # 표시를 그리기 전 원본

        out = det.detect(frame, ts_ms)
        if out is None:
            avg = np.nan                            # 얼굴 없음
        else:
            r, l, avg = openness(out)
        ears.append(avg)

        # NEW: 깜빡임 판정 → 통계
        ev = bd.update(idx, avg)
        if ev is not None:
            stats.add(t_sec, ev["ratio"], ev["incomplete"])
            alert.add(t_sec, ev["ratio"], ev["incomplete"])
            flash_until = idx + int(0.3 * fps)      # 0.3초 동안 깜빡임 글자 표시
            flash_kind = 2 if ev["incomplete"] else 1
        rate = stats.per_minute(t_sec)              # 영상 시간(파일) 또는 실제 시간(웹캠) 기준
        inc = stats.incomplete_ratio(t_sec)         # 최근 60초 불완전 비율 (적으면 None)
        msg = alert.update(t_sec)                   # 알림 문구 (없으면 None)

        # NEW: 화면 = 원본 + 눈 점(그물망) + 아래 패널(그래프·수치) + 위 알림 띠
        proc_fps = n / (time.perf_counter() - t0)
        draw_face(frame, out, mesh)
        dash.push(avg, bd.base, ev)
        view = dash.render(frame, {
            "rate": rate, "inc": inc, "total": stats.total, "n_inc": stats.total_incomplete,
            "state": bd.state, "proc_fps": proc_fps, "mesh": mesh, "alert": msg,
            "flash": flash_kind if idx <= flash_until else 0,
            "k_close": bd.k_close, "k_open": bd.k_open, "k_incomplete": bd.k_incomplete})

        if args.save:                                # NEW: 시연 영상 저장
            if writer is None:
                Path(args.save).parent.mkdir(parents=True, exist_ok=True)
                writer = cv.VideoWriter(args.save, cv.VideoWriter_fourcc(*"mp4v"), fps,
                                        (view.shape[1], view.shape[0]))   # (가로, 세로) 순서
            writer.write(view)
        if args.show:
            try:
                cv.imshow("blink monitor (q: quit, space: pause, m: mesh, b: mark blink)", view)
            except cv.error:                        # 화면 없는 서버: 끄고 계속 (결과는 터미널·파일로)
                print("화면을 열 수 없어 표시를 끕니다 (서버에서는 --no-show 를 쓰세요)")
                args.show = False
                continue
            key = cv.waitKey(0 if paused else args.delay) & 0xFF
            if key == ord("b"):
                marks.append((idx, round(t_sec, 3)))   # 직접 센 깜빡임 (정답 만들기용)
            if key == ord("q"):
                break
            if key == ord(" "):
                paused = not paused                 # True ↔ False (C의 paused = !paused)
            if key == ord("m"):
                mesh = not mesh                     # NEW: 얼굴 그물망 켜기/끄기

    # ---------- 블록 5: 정리, 결과 출력 ----------
    elapsed = time.perf_counter() - t0
    if n > 0:
        print(f"처리 {n}프레임 / {elapsed:.2f}s | 평균 FPS {n / elapsed:.1f} "
              f"| 프레임당 {elapsed / n * 1000:.2f} ms")
    e = np.array(ears)
    if np.any(~np.isnan(e)):
        print(f"EAR 평균 {np.nanmean(e):.3f} | 최소 {np.nanmin(e):.3f} | "
              f"최대 {np.nanmax(e):.3f} | 얼굴 못 찾은 프레임 {np.isnan(e).sum()}")
    minutes = (elapsed if live else n / fps) / 60
    if minutes > 0:
        print(f"깜빡임 {stats.total}회 / {minutes:.2f}분 → 분당 {stats.total / minutes:.1f}회 "
              f"| 길어서 버림 {bd.n_long} | 얼굴 놓쳐 취소 {bd.n_lost} | 설정 {BLINK_PARAMS}")
        print(f"불완전 {stats.total_incomplete}회 "
              f"({stats.total_incomplete / max(stats.total, 1) * 100:.0f}%, 기준 ≥ {bd.k_incomplete}) "
              f"| 연속 깜빡임 분할 {bd.n_split}회 | 휴식 알림 {alert.n_alerts}회")

    if args.plot and len(e) > 0:
        t = np.arange(len(e)) / fps                 # 프레임 번호 → 초
        plt.figure(figsize=(12, 3))
        plt.plot(t, e, lw=0.8)
        for ev in bd.events:                                                   # NEW
            plt.axvspan(ev["start"] / fps, (ev["end"] + 1) / fps, color="red", alpha=0.25)
        plt.xlabel("time (s)")
        plt.ylabel("EAR (avg)")
        plt.title(f"{args.source}  blinks {stats.total}")                      # FIX
        plt.grid(alpha=0.3)
        Path("outputs").mkdir(exist_ok=True)
        plt.savefig("outputs/ear_plot.png", dpi=120, bbox_inches="tight")
        plt.show()                                  # 창을 닫으면 다음 줄로

    det.close()
    cap.release()
    if rec is not None:
        rec.release()
        csv = Path(args.record).with_suffix(".blinks.csv")
        csv.write_text("frame,sec\n" + "".join(f"{f},{t}\n" for f, t in marks), encoding="utf-8")
        print(f"원본 저장: {args.record} | b 키 표시 {len(marks)}회 → {csv}")
    if writer is not None:
        writer.release()
        print(f"저장: {args.save}")
    if args.show:
        cv.destroyAllWindows()


if __name__ == "__main__":
    main()