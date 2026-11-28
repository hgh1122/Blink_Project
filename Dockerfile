# 눈 깜빡임 모니터 — 리눅스 서버용 학습/평가 환경 (GPU, headless)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MPLBACKEND=Agg \
    TF_CPP_MIN_LOG_LEVEL=1 \
    TF_FORCE_GPU_ALLOW_GROWTH=true

# OpenCV/MediaPipe 런타임 의존 라이브러리 + 동영상 처리용 ffmpeg
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 libegl1 libgles2 libglib2.0-0 libgomp1 ffmpeg git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
COPY requirements-docker.txt /tmp/requirements-docker.txt
RUN pip install --upgrade pip && pip install -r /tmp/requirements-docker.txt
# mediapipe가 GUI용 opencv-contrib-python(5.1)을 끌고 오므로 제거하고,
# 프로젝트 기준인 OpenCV 5.0 headless(contrib 포함: FaceDetectorYN 등) 하나만 남김
RUN pip uninstall -y opencv-python opencv-contrib-python opencv-python-headless opencv-contrib-python-headless || true \
    && pip install --no-deps opencv-contrib-python-headless==5.0.0.93

# TF가 pip로 설치된 CUDA 라이브러리 중 libcusolver를 못 찾는 문제 → 경로 직접 지정
ENV LD_LIBRARY_PATH=/usr/local/lib/python3.12/site-packages/nvidia/cublas/lib:/usr/local/lib/python3.12/site-packages/nvidia/cuda_cupti/lib:/usr/local/lib/python3.12/site-packages/nvidia/cuda_nvrtc/lib:/usr/local/lib/python3.12/site-packages/nvidia/cuda_runtime/lib:/usr/local/lib/python3.12/site-packages/nvidia/cudnn/lib:/usr/local/lib/python3.12/site-packages/nvidia/cufft/lib:/usr/local/lib/python3.12/site-packages/nvidia/curand/lib:/usr/local/lib/python3.12/site-packages/nvidia/cusolver/lib:/usr/local/lib/python3.12/site-packages/nvidia/cusparse/lib:/usr/local/lib/python3.12/site-packages/nvidia/nccl/lib:/usr/local/lib/python3.12/site-packages/nvidia/nvjitlink/lib

# 호스트 사용자와 같은 UID/GID로 실행해 마운트한 폴더에 root 소유 파일이 생기지 않게 함
ARG UID=1000
ARG GID=1000
RUN groupadd -g ${GID} dev && useradd -m -u ${UID} -g ${GID} -s /bin/bash dev
USER dev

CMD ["bash"]
