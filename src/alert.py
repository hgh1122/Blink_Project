# ---------- 블록 1: import ----------
from src.stats import BlinkStats


# ---------- 블록 2: 휴식 알림 규칙 (D4) ----------
class RestAlert:
    """최근 window_sec 초의 깜빡임으로 휴식 알림을 낼지 정한다.

    알림 조건 (둘 중 하나라도 맞으면):
      ① 분당 깜빡임이 적다:  참고값 min_rate 미만, 또는 내 평소 값의 rate_drop 배 미만
      ② 불완전 비율이 높다: 참고값 max_incomplete 이상, 또는 내 평소 값 + inc_rise 이상
    참고값 근거: docs/references.md 3절 (화면 읽기 중 분당 약 6~15회, 불완전 약 7~15%)
    '내 평소 값' = 시작 후 personal_sec 초 동안 잰 값 (사람마다 다르기 때문).
    평소 값을 재는 동안은 알리지 않는다 (처음 몇십 초의 적은 표본으로 잘못 알리는 것 방지)
    진단 도구가 아니므로 문구는 '쉬세요'까지만 쓴다.
    """

    def __init__(self, window_sec=300.0, min_rate=8.0, max_incomplete=0.20,
                 personal_sec=120.0, rate_drop=0.6, inc_rise=0.15,
                 show_sec=10.0, cooldown_sec=60.0):
        self.stats = BlinkStats(window_sec=window_sec, min_sec=window_sec / 2)  # 창의 절반은 지나야 판단
        self.window = window_sec
        self.min_rate = min_rate
        self.max_incomplete = max_incomplete
        self.personal_sec = personal_sec
        self.rate_drop = rate_drop
        self.inc_rise = inc_rise
        self.show_sec = show_sec              # 알림 문구를 보여 주는 시간
        self.cooldown = cooldown_sec          # 알림 뒤 다시 알리기까지 최소 간격
        self.personal = None                  # (평소 분당 횟수, 평소 불완전 비율) — 아직 없으면 None
        self.message = None                   # 지금 화면에 띄울 문구
        self.shown_at = -1e9                  # 마지막 알림 시각(초)
        self.n_alerts = 0

    def add(self, t_sec, ratio, incomplete):
        """깜빡임 1회 (main 에서 BlinkStats 와 같이 호출)"""
        self.stats.add(t_sec, ratio, incomplete)

    def update(self, now):
        """매 프레임 호출 → 지금 보여 줄 알림 문구(없으면 None)"""
        rate = self.stats.per_minute(now)
        inc = self.stats.incomplete_ratio(now)

        # (a) 내 평소 값: personal_sec 가 지난 첫 순간에 한 번만 기록
        if self.personal is None and now >= self.personal_sec and rate is not None:
            self.personal = (rate, inc)

        # (b) 알림 조건 확인 (보여 주는 중이거나 쉬는 간격 안이면 건너뜀)
        if self.message is not None and now - self.shown_at > self.show_sec:
            self.message = None                                   # 문구 내리기
        if self.personal is None or now - self.shown_at < self.cooldown:
            return self.message              # 평소 값을 재는 동안(처음 personal_sec 초)은 알리지 않음
        low_rate = rate < self.min_rate
        high_inc = inc is not None and inc >= self.max_incomplete
        if self.personal is not None:
            p_rate, p_inc = self.personal
            low_rate = low_rate or rate < p_rate * self.rate_drop
            if inc is not None and p_inc is not None:
                high_inc = high_inc or inc >= p_inc + self.inc_rise
        if low_rate or high_inc:
            minutes = self.window / 60
            span = f"{minutes:.0f}분" if minutes >= 1 else f"{self.window:.0f}초"
            inc_txt = "" if inc is None else f", 불완전 깜빡임 {inc * 100:.0f}%"   # 깜빡임이 적으면 생략
            self.message = f"최근 {span} 분당 깜빡임 {rate:.0f}회{inc_txt} — 잠시 눈을 쉬세요"
            self.shown_at = now
            self.n_alerts += 1
        return self.message


# ---------- 블록 3: 단독 테스트 (python -m src.alert) ----------
if __name__ == "__main__":
    al = RestAlert(window_sec=60, personal_sec=60, cooldown_sec=30)
    # 0~60초: 3초마다 깜빡임(분당 20회, 불완전 10%) → 평소 값
    # 60~180초: 10초마다 깜빡임(분당 6회), 절반이 불완전 → 알림이 떠야 함
    t, k = 0.0, 0
    events = []
    while t < 60:
        events.append((t, k % 10 == 0)); t += 3; k += 1
    while t < 180:
        events.append((t, k % 2 == 0)); t += 10; k += 1
    i = 0
    for now in range(0, 181):
        while i < len(events) and events[i][0] <= now:
            al.add(events[i][0], 0.5 if events[i][1] else 0.1, events[i][1]); i += 1
        msg = al.update(now)
        if now in (30, 60, 90, 120, 150, 180) or (msg and now == al.shown_at):
            print(f"{now:>3}s | 평소 {al.personal and tuple(round(x, 2) for x in al.personal)} | {msg}")
    print("알림 횟수", al.n_alerts)
