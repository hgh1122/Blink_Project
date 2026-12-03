# ---------- 블록 1: import ----------
from collections import deque


# ✍✍✍ 손코딩 구간 시작 ✍✍✍
# ---------- 블록 2: 최근 N초 깜빡임 통계 ----------
class BlinkStats:
    """깜빡임이 끝난 시각을 모아 두고, 최근 window_sec 초 동안의 분당 횟수를 계산"""

    def __init__(self, window_sec=60.0, min_sec=10.0):
        self.window = window_sec                    # 최근 60초만 봄 (슬라이딩 윈도)
        self.min_sec = min_sec                      # 시작 후 10초 전에는 계산 안 함
        self.recent = deque()                       # [(끝난 시각 초, ratio), ...] 오래된 것이 앞
        self.total = 0                              # 시작부터 지금까지 전체 횟수

    def add(self, t_sec, ratio):
        """깜빡임 1회 기록 (ratio = 최소 EAR / 기준값, 불완전 판정에 쓸 예정)"""
        self.recent.append((t_sec, ratio))
        self.total += 1

    def per_minute(self, now_sec):
        """최근 window 초 안의 깜빡임 수 → 분당 횟수. 아직 시간이 너무 짧으면 None"""
        while self.recent and self.recent[0][0] < now_sec - self.window:
            self.recent.popleft()                   # 창 밖으로 나간 오래된 기록 버림
        span = min(now_sec, self.window)            # 시작 후 60초 전에는 지난 시간만큼만
        if span < self.min_sec:
            return None
        return len(self.recent) * 60.0 / span
# ✍✍✍ 손코딩 구간 끝 ✍✍✍


# ---------- 블록 3: 단독 테스트 (python -m src.stats) ----------
if __name__ == "__main__":
    events = [2, 5, 12, 20, 33, 61, 70, 95]          # 깜빡임이 끝난 시각(초), 시간 순서
    st = BlinkStats(window_sec=60)
    i = 0
    for now in range(0, 131):                       # 1초씩 시간이 흐른다고 가정
        while i < len(events) and events[i] <= now: # 지금까지 끝난 깜빡임만 기록
            st.add(events[i], 0.2)
            i += 1
        if now in (5, 30, 60, 95, 130):
            r = st.per_minute(now)
            print(f"now {now:>3}s | 창 안 {len(st.recent)}회 | 분당 "
                  f"{'측정 중' if r is None else f'{r:.1f}'} | 전체 {st.total}")