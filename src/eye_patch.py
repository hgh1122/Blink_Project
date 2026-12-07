# ---------- 블록 1: import, 설정 ----------
import numpy as np
import cv2 as cv

PATCH = 32          # CNN 입력 크기 (32×32 흑백)
SCALE = 1.6         # 잘라낼 정사각형 한 변 = 눈 너비 × 1.6 (눈꺼풀·눈썹 일부 포함)


# ---------- 블록 2: 눈 하나 잘라내기 ----------
def eye_patch(frame_bgr, eye, flip=False):
    """eye: (6, 2) 눈 점 [p1..p6] → (32, 32) float32, 0~1.
    두 눈꼬리(p1, p4) 가운데를 중심으로, 눈 너비 × 1.6 정사각형을 잘라 흑백·크기 맞춤.
    flip=True 면 좌우 반전 (왼눈을 오른눈 모양으로 맞춰서 한 모델로 두 눈을 처리)"""
    p1, p4 = eye[0], eye[3]
    cx, cy = (p1 + p4) / 2.0
    half = max(np.linalg.norm(p4 - p1) * SCALE / 2.0, 4.0)
    x0, y0 = int(round(cx - half)), int(round(cy - half))
    x1, y1 = int(round(cx + half)), int(round(cy + half))
    h, w = frame_bgr.shape[:2]
    gray = cv.cvtColor(frame_bgr, cv.COLOR_BGR2GRAY)
    pad = int(half) + 2                                   # 화면 가장자리에서도 잘리도록 여백
    gray = cv.copyMakeBorder(gray, pad, pad, pad, pad, cv.BORDER_REPLICATE)
    crop = gray[y0 + pad:y1 + pad, x0 + pad:x1 + pad]     # 슬라이싱은 [y, x] 순서
    crop = cv.resize(crop, (PATCH, PATCH), interpolation=cv.INTER_AREA)
    crop = cv.equalizeHist(crop)                          # 밝기 차이 줄이기 (교재 3장 히스토그램 평활화)
    if flip:
        crop = cv.flip(crop, 1)                           # 1 = 좌우 반전
    return crop.astype(np.float32) / 255.0


def both_patches(frame_bgr, out):
    """FaceEyeDetector 결과 → (2, 32, 32): [오른눈, 왼눈(좌우 반전)]"""
    return np.stack([eye_patch(frame_bgr, out["right"]),
                     eye_patch(frame_bgr, out["left"], flip=True)])
