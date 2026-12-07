"""눈 열림/닫힘 CNN 학습 (Eyeblink8 사람 라벨) → models/eye_cnn.keras
먼저: uv run python -m train.make_eye_crops
실행: uv run python -m train.train_eye_cnn
구조는 수업 cnn_base.py(Conv → Pool 반복 → Dense)를 눈 패치(32×32 흑백)에 맞게 확장"""
# ---------- 블록 1: import, 설정 ----------
from pathlib import Path
import numpy as np
import keras
from keras import layers

CROPS = Path("outputs/eye_crops")
EB8 = Path("data/eyeblink8/eyeblink8")
VAL_VIDEO = "10"                 # 이 영상은 학습에 안 쓰고 조기 종료(검증)에만 사용
OPEN_PER_CLOSED = 3              # 뜬 눈이 훨씬 많아서 감은 눈의 3배만 뽑음 (불균형 완화)
SEED = 0


# ---------- 블록 2: .tag → 프레임별 라벨 ----------
def frame_labels(tag_path, n_frames):
    """1 = 두 눈 완전히 감김(C), 0 = 깜빡임에서 3프레임 이상 떨어진 뜬 눈, -1 = 애매(학습 제외)"""
    lab = np.full(n_frames, -1, np.int8)
    lines = Path(tag_path).read_text(encoding="utf-8", errors="replace").splitlines()
    rows = [l.split(":") for l in lines[lines.index("#start") + 1:] if l.strip() and not l.startswith("#")]
    blink = np.zeros(n_frames, bool)
    for r in rows:
        f = int(r[0])
        if f >= n_frames:
            continue
        if int(r[1]) != -1:
            blink[f] = True
            if r[3] == "C" and r[5] == "C":      # 왼눈·오른눈 모두 완전히 감김
                lab[f] = 1
    near = np.convolve(blink, np.ones(7), mode="same") > 0   # 깜빡임 앞뒤 3프레임
    for r in rows:
        f = int(r[0])
        if f < n_frames and not near[f]:
            lab[f] = 0
    return lab


def load_video(stem_dir):
    v = next(stem_dir.glob("*.avi"))
    d = np.load(CROPS / f"{v.stem}.npz")
    lab = frame_labels(v.with_suffix(".tag"), len(d["ok"]))
    lab[~d["ok"]] = -1                            # 얼굴 못 찾은 프레임 제외
    return d["patches"], lab


# ---------- 블록 3: 학습 데이터 만들기 ----------
def make_set(dirs, rng, balance=True):
    xs, ys = [], []
    for d in dirs:
        p, lab = load_video(d)
        closed = np.where(lab == 1)[0]
        opened = np.where(lab == 0)[0]
        if balance:
            opened = rng.choice(opened, min(len(opened), OPEN_PER_CLOSED * len(closed)), replace=False)
        for idx, y in ((closed, 1), (opened, 0)):
            xs.append(p[idx].reshape(-1, 32, 32))  # 두 눈을 각각 한 장으로: (프레임×2, 32, 32)
            ys.append(np.full(len(idx) * 2, y, np.float32))
    x = np.concatenate(xs).astype(np.float32)[..., None] / 255.0   # (N, 32, 32, 1), 0~1
    return x, np.concatenate(ys)


# ---------- 블록 4: 모델 (cnn_base 구조 확장) ----------
def build_model():
    model = keras.Sequential([
        keras.Input((32, 32, 1)),
        layers.RandomTranslation(0.1, 0.1),          # 학습 때만: 위치 조금 흔들기 (눈 점 오차 대비)
        layers.RandomContrast(0.3),                  # 학습 때만: 대비 흔들기 (조명 차이 대비)
        layers.Conv2D(32, 3, padding="same", activation="relu"),
        layers.MaxPooling2D(),                       # 32 → 16
        layers.Conv2D(64, 3, padding="same", activation="relu"),
        layers.MaxPooling2D(),                       # 16 → 8
        layers.Conv2D(128, 3, padding="same", activation="relu"),
        layers.MaxPooling2D(),                       # 8 → 4
        layers.Flatten(),
        layers.Dense(128, activation="relu"),
        layers.Dropout(0.5),
        layers.Dense(1, activation="sigmoid"),       # 출력 = 감았을 확률 (0~1)
    ])
    model.compile(optimizer="adam", loss="binary_crossentropy", metrics=["accuracy"])
    return model


# ---------- 블록 5: 실행 ----------
if __name__ == "__main__":
    keras.utils.set_random_seed(SEED)
    rng = np.random.default_rng(SEED)
    dirs = sorted(d for d in EB8.iterdir() if d.is_dir())
    train_dirs = [d for d in dirs if d.name != VAL_VIDEO]
    x_tr, y_tr = make_set(train_dirs, rng)
    x_va, y_va = make_set([EB8 / VAL_VIDEO], rng)
    print(f"학습 {len(y_tr)}장 (감음 {int(y_tr.sum())}) | 검증 {len(y_va)}장 (감음 {int(y_va.sum())})")

    model = build_model()
    model.summary()
    stop = keras.callbacks.EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True)
    hist = model.fit(x_tr, y_tr, validation_data=(x_va, y_va), epochs=40, batch_size=128,
                     callbacks=[stop], verbose=2)
    Path("models").mkdir(exist_ok=True)
    model.save("models/eye_cnn.keras")
    va_acc = model.evaluate(x_va, y_va, verbose=0)[1]
    print(f"저장: models/eye_cnn.keras | 검증 정확도 {va_acc:.3f} | 에폭 {len(hist.history['loss'])}")
