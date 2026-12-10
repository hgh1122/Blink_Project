"""웹캠 화면 녹화(OBS) → 슬라이드용 클립 2개 + 자막 넣은 데모 영상."""
import subprocess, sys
SRC=sys.argv[1]; OUT='.'
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'
CROP='crop=426:474:41:56,scale=640:712:flags=lanczos'   # 프로그램 창(640x712)만 잘라 원래 크기로
ENC=['-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-r','24','-an']
def run(a): subprocess.run(['ffmpeg','-loglevel','error','-y']+a,check=True)
def esc(t): return t.replace(':','\\:').replace("'","\u2019")
# 1) 슬라이드용 클립 (자막 없음)
run(['-ss','58.0','-i',SRC,'-t','4.2','-vf',CROP]+ENC+['-movflags','+faststart',f'{OUT}/webcam_guide_green.mp4'])
run(['-ss','52.5','-i',SRC,'-t','9.6','-vf',CROP]+ENC+['-movflags','+faststart',f'{OUT}/webcam_face_lost_pause.mp4'])
# 2) 데모 영상: 구간마다 아래 자막 막대
segs=[(42.0,8.5,'① 감지 시작 → 타원에 얼굴을 맞추면 초록 → 3초 보정'),
      (50.5,3.8,'② 실시간 깜빡임 감지'),
      (54.3,7.7,'③ 자리를 비우면 일시정지 → 돌아와 타원에 맞추면 이어서 감지'),
      (62.0,6.0,'④ 분당 깜빡임 · 불완전 비율 실시간 표시')]
parts=[]
for i,(ss,t,cap) in enumerate(segs):
    vf=(f"{CROP},pad=640:768:0:0:color=0x1B2330,"
        f"drawtext=fontfile={FONT}:text='{esc(cap)}':fontsize=21:fontcolor=white:x=(w-text_w)/2:y=712+(56-text_h)/2")
    p=f'seg{i}.mp4'; run(['-ss',str(ss),'-i',SRC,'-t',str(t),'-vf',vf]+ENC+[p]); parts.append(p)
# 분석 화면: 녹화 89.5초의 report 창을 잘라 4초 정지 화면
vf=(f"crop=664:420:413:88,scale=640:-2:flags=lanczos,pad=640:768:0:(712-ih)/2:color=0x1B2330,"
    f"drawtext=fontfile={FONT}:text='{esc('⑤ 감지 종료 → 분석 화면 (깜빡임 · 불완전 표시)')}':fontsize=21:fontcolor=white:x=(w-text_w)/2:y=712+(56-text_h)/2")
run(['-ss','89.5','-i',SRC,'-frames:v','1','-vf',vf,'rep.png'])
run(['-loop','1','-i','rep.png','-t','4']+ENC+['seg9.mp4']); parts.append('seg9.mp4')
open('list.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
run(['-f','concat','-safe','0','-i','list.txt','-c','copy','-movflags','+faststart',f'{OUT}/blink_monitor_demo.mp4'])
