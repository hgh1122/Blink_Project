# ---------- 블록 1: import, 설정 ----------
import argparse
from collections import deque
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
from src.ui import Dashboard, draw_face, put_texts                         # 화면 패널·그물망
from src.camera import CamReader, setup_webcam                               # NEW: 웹캠 읽기 스레드
from src.session import (Session, draw_guide, draw_calib_bar, overlay_items,   # NEW: 화면 흐름
                         add_bar, draw_help, save_report)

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
    if source.isdigit():
        w, h, f = setup_webcam(cap)                 # 640x480, 30fps, MJPG 요청 (안 되는 카메라는 무시)
        print(f"웹캠 설정: {w}x{h}, 카메라가 알려 준 fps {f:.0f}")
        cap = CamReader(cap)                        # 읽기는 다른 스레드에서 (처리와 동시에)
    return cap


def measure_fps(cap, live, n=60):
    """실제 fps 를 측정한다. 실패하면 0 을 돌려준다.
    - 영상 파일: 앞 n 프레임의 시각(ms)을 읽어 프레임 간격의 중앙값으로 계산 → 처음으로 되감기
      (휴대폰 영상은 fps 가 조금씩 흔들려서 기록값보다 실제 시각이 정확함)
    - 웹캠: 읽기 + 얼굴 찾기를 n/2 번 하는 데 걸린 실제 시간으로 계산.
      처리가 카메라보다 느리면 실제로 판정에 들어가는 속도는 처리 속도이므로 얼굴 찾기까지 포함해서 잰다.
    """
    if live:
        tmp = FaceEyeDetector(blendshapes=False)                     # 측정 전용 (MediaPipe 시각이 본 루프와 섞이지 않게 따로 만듦)
        cap.read()                                  # 첫 프레임은 카메라 켜는 시간이 섞여서 버림
        got = 0
        t0 = time.perf_counter()
        for i in range(n // 2):                     # 약 1초
            ok, f = cap.read()
            if ok:
                tmp.detect(f, i * 40)
                got += 1
        dt = time.perf_counter() - t0
        tmp.close()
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
    realtime = args.delay == 0 and not live         # 영상을 원래 속도로 재생할지 (웹캠은 원래 실시간)
    if args.delay == 0:
        args.delay = 1
    print(f"입력: {args.source} | 기록 fps {src_fps:.1f} | 측정 fps {meas_fps:.1f} "
          f"| 사용 fps {fps:.1f} ({how}) | 총 프레임 {n_total}")

    det = FaceEyeDetector(blendshapes=False)        # 모델 로드는 루프 밖에서 한 번만 (blendshape 안 씀)
    bd = BlinkDetector(fps, **BLINK_PARAMS)         # NEW: dict 를 이름=값 인자로 풀어서 전달
    stats = BlinkStats(window_sec=60)               # 화면 표시용: 최근 60초
    alert = RestAlert(window_sec=args.alert_window,                         # NEW: 알림 판단용 (기본 5분)
                      personal_sec=min(120.0, args.alert_window))
    dash = Dashboard(fps)                                                   # NEW: 아래 패널
    sess = Session(live)                            # NEW: 대기 → 얼굴 맞추기 → 감지 ↔ 일시정지 → 분석
    mesh = args.mesh
    writer = None
    ears = []                                       # 감지한 프레임의 평균 EAR (얼굴 없으면 nan)
    t_list, r_list = [], []                         # 분석 화면용: 감지 시간(초), EAR/기준값
    events = []                                     # 분석 화면용: (감지 시간, ratio, 불완전 여부)
    paused = False                                  # 스페이스로 화면 멈춤 토글
    flash_until = -1.0                              # 이 감지 시간까지 깜빡임 글자 표시
    flash_kind = 0                                  # 1 완전, 2 불완전
    rec = None                                      # --record: 원본 영상 저장
    marks = []                                      # --record: b 키로 표시한 깜빡임 (프레임, 초)
    quit_now = False                                # q = 분석 없이 바로 끝
    WIN = "blink monitor (H: help)"                 # 창 제목은 영문 (윈도우에서 한글 제목은 깨짐)
    if args.show:
        try:
            cv.namedWindow(WIN, cv.WINDOW_AUTOSIZE)  # 창 크기 = 영상 크기 → 클릭 좌표 = 이미지 좌표
            cv.setMouseCallback(WIN, sess.on_mouse)  # 클릭하면 sess.on_mouse 가 불림 (버튼용)
        except cv.error:                            # 화면 없는 서버
            print("화면을 열 수 없어 표시를 끕니다 (서버에서는 --no-show 를 쓰세요)")
            args.show = False
    if not args.show and live:
        raise SystemExit("웹캠 모드는 화면이 필요합니다")

    n = 0                                           # 읽은 프레임 수
    k = 0                                           # 깜빡임 판정에 넣은 프레임 수 (BlinkDetector 프레임 번호)
    loop_t = deque(maxlen=30)                       # 최근 30프레임 시각 → 실제 루프 속도 (화면 그리기까지 포함)
    run_t = deque(maxlen=150)                       # ★ 감지 중 최근 150프레임(약 5초) 시각 → 판정 fps 다시 맞추기용
    n_refps = 0
    t0 = time.perf_counter()
    T = {"read": 0.0, "detect": 0.0, "draw": 0.0, "show": 0.0}   # 단계별 누적 시간 (끝날 때 평균 출력)
    while True:
        tq = time.perf_counter()
        t_frame = tq                                # 이번 프레임을 시작한 시각 (재생 속도 맞추기용)
        ret, frame = cap.read()
        T["read"] += time.perf_counter() - tq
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
        if live:
            frame = cv.flip(frame, 1)               # NEW: 거울처럼 좌우 반전 (가이드 방향 안내가 자연스러움)
        fh, fw = frame.shape[:2]
        loop_t.append(time.perf_counter())

        tq = time.perf_counter()
        out = det.detect(frame, ts_ms)
        T["detect"] += time.perf_counter() - tq
        st = sess.update(out, t_sec, fw, fh)        # NEW: 화면 흐름 상태 갱신
        if st["recal"]:                             # 처음 시작 또는 오래 비웠다 돌아옴 → 기준값 다시 측정
            if len(loop_t) >= 10:                   # 얼굴 맞추는 동안 잰 실제 루프 속도로 판정기 fps 를 맞춤
                fps = (len(loop_t) - 1) / (loop_t[-1] - loop_t[0])
                dash = Dashboard(fps)
            print(f"감지 시작 (실제 처리 {fps:.1f} fps 로 판정)")
            bd = BlinkDetector(fps, **BLINK_PARAMS)
        t_act = sess.t_act                          # 실제 감지 시간 (대기·일시정지 제외)
        if live and sess.phase == "RUN":            # ★ 웹캠: 감지 중 실제 속도가 판정 fps 와 5% 넘게 다르면 다시 맞춤
            run_t.append(loop_t[-1])
            if len(run_t) == run_t.maxlen and bd.state == "OPEN":
                f_now = (len(run_t) - 1) / (run_t[-1] - run_t[0])
                if abs(f_now - bd.fps) / bd.fps > 0.05:
                    bd.set_fps(f_now)
                    n_refps += 1
                    print(f"판정 fps 다시 맞춤: {f_now:.1f}")
                run_t.clear()
        elif not live or sess.phase != "RUN":
            run_t.clear()

        ev = None
        avg = np.nan
        if st["feed"]:                              # 감지 중인 프레임만 판정·통계에 넣음
            if out is not None:
                r, l, avg = openness(out)
            ears.append(avg)
            ev = bd.update(k, avg)
            k += 1
            if ev is not None:
                stats.add(t_act, ev["ratio"], ev["incomplete"])
                alert.add(t_act, ev["ratio"], ev["incomplete"])
                events.append((t_act, ev["ratio"], ev["incomplete"]))
                flash_until = t_act + 0.3           # 0.3초 동안 깜빡임 글자 표시
                flash_kind = 2 if ev["incomplete"] else 1
            t_list.append(t_act)
            r_list.append(avg / bd.base if bd.base else np.nan)
            dash.push(avg, bd.base, ev)
        rate = stats.per_minute(t_act)              # 감지 시간 기준 (일시정지 시간은 빠짐)
        inc = stats.incomplete_ratio(t_act)         # 최근 60초 불완전 비율 (적으면 None)
        msg = alert.update(t_act) if sess.phase == "RUN" else None   # 알림 문구 (없으면 None)

        # 화면 = 원본(+가이드/눈 점) + 아래 패널(그래프·수치) + 맨 아래 버튼 줄 (+ 도움말)
        tq = time.perf_counter()
        if args.show or args.save:
            calib = None
            if sess.phase == "RUN" and bd.base is None:              # 기준값 재는 중 (처음 3초)
                calib = min(1.0, len(bd.buf) / max(bd.warmup, 1))
            if sess.phase == "ALIGN":
                draw_guide(frame, out, sess.ok)
            elif sess.phase == "RUN":
                draw_face(frame, out, mesh)
                if calib is not None:
                    draw_calib_bar(frame, calib)
            put_texts(frame, overlay_items(sess, frame.shape, calib))
            proc_fps = ((len(loop_t) - 1) / (loop_t[-1] - loop_t[0])   # 최근 30프레임 속도
                        if len(loop_t) >= 2 else 0.0)
            view = dash.render(frame, {
                "rate": rate, "inc": inc, "total": stats.total, "n_inc": stats.total_incomplete,
                "state": bd.state, "proc_fps": proc_fps, "mesh": mesh, "alert": msg,
                "flash": flash_kind if t_act <= flash_until else 0,
                "k_close": bd.k_close, "k_open": bd.k_open, "k_incomplete": bd.k_incomplete})
            view = add_bar(sess, view, live)
            if sess.help:
                view = draw_help(view)
        T["draw"] += time.perf_counter() - tq

        if args.save:                                # NEW: 시연 영상 저장
            if writer is None:
                Path(args.save).parent.mkdir(parents=True, exist_ok=True)
                writer = cv.VideoWriter(args.save, cv.VideoWriter_fourcc(*"mp4v"), fps,
                                        (view.shape[1], view.shape[0]))   # (가로, 세로) 순서
            writer.write(view)
        if args.show:
            tq = time.perf_counter()
            cv.imshow(WIN, view)
            wait = args.delay
            if realtime:                            # 1프레임 시간(1000/fps ms)에서 처리에 쓴 시간을 빼고 기다림
                wait = max(1, int(1000 / fps - (time.perf_counter() - t_frame) * 1000))
            key = cv.waitKey(0 if paused else wait) & 0xFF
            T["show"] += time.perf_counter() - tq
            if cv.getWindowProperty(WIN, cv.WND_PROP_VISIBLE) < 1:   # 창 X 버튼 = q 와 같음
                quit_now = True
                break
            if key == ord("b"):
                marks.append((idx, round(t_sec, 3)))   # 직접 센 깜빡임 (정답 만들기용)
            if key == ord("q"):
                quit_now = True
                break
            if key == ord(" "):
                paused = not paused                 # True ↔ False (C의 paused = !paused)
            if key == ord("m"):
                mesh = not mesh                     # 얼굴 그물망 켜기/끄기
            # 키와 버튼은 같은 명령으로 처리 (s 시작, e 종료, h 도움말)
            cmd = {ord("s"): "start", ord("e"): "stop", ord("h"): "help"}.get(key)
            if sess.clicked:                        # 마우스로 누른 버튼
                cmd, sess.clicked = sess.clicked, None
            if cmd:
                sess.command(cmd)
            if sess.ended:
                break

    # ---------- 블록 5: 정리, 결과 출력 ----------
    elapsed = time.perf_counter() - t0
    if n > 0:
        print(f"처리 {n}프레임 / {elapsed:.2f}s | 평균 FPS {n / elapsed:.1f} "
              f"| 프레임당 {elapsed / n * 1000:.2f} ms")
        print("단계별 평균 ms: " + " | ".join(f"{k} {v / n * 1000:.1f}" for k, v in T.items())
              + "  (read 가 크면 카메라가 느린 것, detect 가 크면 CPU 가 느린 것, "
              "영상 원래 속도 재생이면 show 에 일부러 기다린 시간이 들어감)")
        if live:
            print(f"처리가 못 따라가 버린 카메라 프레임 {cap.n_drop}개")
    e = np.array(ears)
    if np.any(~np.isnan(e)):
        print(f"EAR 평균 {np.nanmean(e):.3f} | 최소 {np.nanmin(e):.3f} | "
              f"최대 {np.nanmax(e):.3f} | 얼굴 못 찾은 프레임 {np.isnan(e).sum()}")
    minutes = sess.t_act / 60                       # 감지 시간 (웹캠은 대기·일시정지 제외)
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

    # NEW: 분석 화면 (q 로 끝냈거나 감지를 안 했으면 생략)
    if not quit_now and sess.t_act > 1.0:
        report = save_report(args.source, t_list, r_list, events, sess.pauses, sess.t_act)
        if args.show:
            cv.imshow("blink report (any key: close)", report)
            cv.waitKey(0)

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