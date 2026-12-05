# ---------- 블록 1: import ----------
from collections import deque


# ✍✍✍ 손코딩 구간 시작 ✍✍✍
# ---------- 블록 2: 최근 N초 깜빡임 통계 ----------
class BlinkStats:
    """깜빡임이 끝난 시각을 모아 두고, 최근 window_sec 초 동안의 분당 횟수와 불완전 비율을 계산"""

    def __init__(self, window_sec=60.0, min_sec=10.0, min_count=5):
        self.window = window_sec                    # 최근 60초만 봄 (슬라이딩 윈도)
        self.min_sec = min_sec                      # 시작 후 10초 전에는 계산 안 함
        self.min_count = min_count                  # ★ 깜빡임이 5회 미만이면 비율 계산 안 함
        self.recent = deque()                       # [(끝난 시각 초, ratio, 불완전 여부), ...]
        self.total = 0                              # 시작부터 지금까지 전체 횟수
        self.total_incomplete = 0                   # ★ 시작부터 지금까지 불완전 횟수

    def add(self, t_sec, ratio, incomplete=False):
        """깜빡임 1회 기록 (ratio = 최소 EAR / 기준값, incomplete = 덜 감았는지)"""
        self.recent.append((t_sec, ratio, incomplete))
        self.total += 1
        if incomplete:
            self.total_incomplete += 1

    def _trim(self, now_sec):
        """창 밖으로 나간 오래된 기록 버림 (두 계산이 같이 씀)"""
        while self.recent and self.recent[0][0] < now_sec - self.window:
            self.recent.popleft()

    def per_minute(self, now_sec):
        """최근 window 초 안의 깜빡임 수 → 분당 횟수. 아직 시간이 너무 짧으면 None"""
        self._trim(now_sec)
        span = min(now_sec, self.window)            # 시작 후 60초 전에는 지난 시간만큼만
        if span < self.min_sec:
            return None
        return len(self.recent) * 60.0 / span

    def incomplete_ratio(self, now_sec):
        """★ 최근 window 초 안의 깜빡임 중 불완전 비율(0~1). 깜빡임이 너무 적으면 None"""
        self._trim(now_sec)
        n = len(self.recent)
        if n < self.min_count:
            return None
        n_inc = sum(1 for _, _, inc in self.recent if inc)   # inc 가 True 인 것만 셈
        return n_inc / n
# ✍✍✍ 손코딩 구간 끝 ✍✍✍


# ---------- 블록 3: 단독 테스트 (python -m src.stats) ----------
if __name__ == "__main__":
    # (끝난 시각 초, 불완전 여부) — 시간 순서
    events = [(2, False), (5, True), (12, False), (20, False), (33, True),
              (61, True), (70, False), (95, True)]
    st = BlinkStats(window_sec=60, min_count=3)
    i = 0
    for now in range(0, 131):                       # 1초씩 시간이 흐른다고 가정
        while i < len(events) and events[i][0] <= now:   # 지금까지 끝난 깜빡임만 기록
            t, inc = events[i]
            st.add(t, 0.5 if inc else 0.1, inc)
            i += 1
        if now in (5, 30, 60, 95, 130):
            r = st.per_minute(now)
            q = st.incomplete_ratio(now)
            print(f"now {now:>3}s | 창 안 {len(st.recent)}회 | 분당 "
                  f"{'측정 중' if r is None else f'{r:.1f}'} | 불완전 "
                  f"{'측정 중' if q is None else f'{q * 100:.0f}%'} | "
                  f"전체 {st.total} (불완전 {st.total_incomplete})")
