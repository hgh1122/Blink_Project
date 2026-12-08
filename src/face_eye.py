# ---------- 블록 1: import, 상수 ----------

from pathlib import Path
import numpy as np
import cv2 as cv
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

# 이 파일(src/face_eye.py) 기준으로 한 칸 위 폴더의 models/  → 실행 위치와 무관
MODEL_PATH = Path(__file__).parent.parent / "models" / "face_landmarker.task"

# EAR용 6포인트 인덱스: p1 눈꼬리, p2·p3 위 눈꺼풀, p4 반대쪽 눈꼬리, p5·p6 아래 눈꺼풀
RIGHT_EYE = [33, 160, 158, 133, 153, 144]   # 촬영된 사람의 오른쪽 눈 (화면에서는 왼쪽)
LEFT_EYE = [362, 385, 387, 263, 373, 380]   # 촬영된 사람의 왼쪽 눈

# ---------- 블록 2: 검출기 클래스 ----------
class FaceEyeDetector:
    def __init__(self, model_path=MODEL_PATH, blendshapes=True):
        opts = vision.FaceLandmarkerOptions(
            base_options=mpt.BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.VIDEO,  # 연속 프레임용 (앞 프레임 결과로 추적)
            num_faces=1,                            # 화면 사용자 1명만
            output_face_blendshapes=blendshapes)    # eyeBlink 점수 (평가 비교용). main.py 는 안 써서 끔 (조금 빨라짐)
        self.landmarker = vision.FaceLandmarker.create_from_options(opts)
        
    def detect(self, frame_bgr, timestamp_ms):
        h, w = frame_bgr.shape[:2]
        rgb = cv.cvtColor(frame_bgr, cv.COLOR_BGR2RGB)          # MediaPipe는 RGB 입력
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self.landmarker.detect_for_video(image, timestamp_ms)

        if not result.face_landmarks:                           # 얼굴을 못 찾음
            return None
        lms = result.face_landmarks[0]                          # 첫 번째 얼굴의 점 목록
        pts = np.array([[p.x * w, p.y * h] for p in lms], dtype=np.float32)  # 0~1 → 픽셀
        blend = {c.category_name: c.score for c in (result.face_blendshapes or [[]])[0]
                 if c.category_name in ("eyeBlinkLeft", "eyeBlinkRight")}   # 끈 경우 빈 dict
        return {"right": pts[RIGHT_EYE], "left": pts[LEFT_EYE], "blend": blend,
                "all": pts}                                     # 478점 전체 (화면의 얼굴 그물망용)

    def close(self):
        self.landmarker.close()
        
# ---------- 블록 3: 단독 테스트 (python src/face_eye.py) ----------
if __name__ == "__main__":
    cap = cv.VideoCapture("data/talking_face/talkingFace/talking.avi")
    ret, frame = cap.read()
    if not ret:
        raise SystemExit("프레임을 읽을 수 없음")

    det = FaceEyeDetector()
    out = det.detect(frame, 0)
    det.close()
    cap.release()
    if out is None:
        raise SystemExit("얼굴 없음")

    # 두 눈을 모두 포함하는 영역을 잘라서 S배 확대
    both = np.vstack([out["right"], out["left"]])        # (12, 2): 두 눈 점을 위아래로 합침
    x0, y0 = (both.min(axis=0) - 20).astype(int)         # 왼쪽 위 모서리 (여백 20px)
    x1, y1 = (both.max(axis=0) + 20).astype(int)         # 오른쪽 아래 모서리
    S = 4
    zoom = cv.resize(frame[y0:y1, x0:x1], None, fx=S, fy=S)   # 슬라이싱은 [y, x] 순서!

    # 점과 번호 그리기 (빨강 = right, 파랑 = left)
    for name, color in (("right", (0, 0, 255)), ("left", (255, 0, 0))):
        for i, (x, y) in enumerate(out[name]):
            zx, zy = int((x - x0) * S), int((y - y0) * S)    # 원본 좌표 → 확대 영상 좌표
            cv.circle(zoom, (zx, zy), 4, color, -1)          # -1 = 속을 채운 원
            cv.putText(zoom, f"p{i + 1}", (zx + 5, zy - 5),
                       cv.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

    Path("outputs").mkdir(exist_ok=True)                 # 폴더 없으면 생성 (gitignore 대상)
    cv.imwrite("outputs/face_eye_test.png", zoom)
    cv.imshow("face_eye test (press any key)", zoom)
    cv.waitKey(0)                                        # 키를 누를 때까지 대기
    cv.destroyAllWindows()