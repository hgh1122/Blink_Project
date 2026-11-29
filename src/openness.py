# ---------- 블록 1: import ----------
import numpy as np


# ---------- 블록 2: EAR (Eye Aspect Ratio) ----------
def ear(eye):
    """eye: (6, 2) 픽셀 좌표 [p1..p6] → EAR (뜬 눈 약 0.25~0.3, 감으면 0 쪽으로)"""
    p1, p2, p3, p4, p5, p6 = eye            # (6, 2) 배열의 행 6개를 하나씩 꺼냄
    v1 = np.linalg.norm(p2 - p6)            # 세로 거리 1
    v2 = np.linalg.norm(p3 - p5)            # 세로 거리 2
    h = np.linalg.norm(p1 - p4)             # 가로 거리 (눈 너비)
    if h < 1e-6:                            # 0으로 나누기 방지
        return 0.0
    return float((v1 + v2) / (2.0 * h))


# ---------- 블록 3: 두 눈 ----------
def openness(eyes):
    """eyes: FaceEyeDetector.detect() 결과 dict → (오른쪽 EAR, 왼쪽 EAR, 평균)"""
    ear_r = ear(eyes["right"])              # FIX: l(엘) 대신 헷갈리지 않는 이름
    ear_l = ear(eyes["left"])
    return ear_r, ear_l, (ear_r + ear_l) / 2.0


# ---------- 블록 4: 단독 테스트 (python src/openness.py) ----------
if __name__ == "__main__":
    # face_eye.py 테스트에서 나온 talking.avi 첫 프레임의 right 눈 좌표
    eye = np.array([[305.96, 265.70], [314.61, 256.25], [331.60, 251.75],
                    [353.09, 259.49], [335.46, 265.07], [319.03, 268.05]], np.float32)
    print("뜬 눈 EAR (손계산 0.28):", round(ear(eye), 3))

    closed = eye.copy()                     # 복사본 (원본 eye 는 그대로)
    closed[[1, 2], 1] = closed[[5, 4], 1]   # p2, p3 의 y ← p6, p5 의 y  (위 눈꺼풀을 내림)
    print("감은 눈 흉내 EAR:", round(ear(closed), 3))

    # 두 눈 평균 확인: 같은 눈을 양쪽에 넣으면 평균 = 그 값이어야 함
    print("openness:", openness({"right": eye, "left": closed}))