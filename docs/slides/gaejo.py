"""PPT 문구를 개조식으로 (~다/~까 문장 → 명사형·~함/~음 종결)"""
import sys
from pptx import Presentation

SRC, OUT = sys.argv[1], sys.argv[2]
EDITS = {
    4: [("깜빡임 횟수만으로는 부족하고, 완전성은 재기 어렵다", "깜빡임 횟수만으로는 부족, 완전성 측정은 어려움"),
        ("→ 일반 웹캠으로, 실시간으로 잴 수 있을까?", "→ 일반 웹캠 기반 실시간 측정 필요"),
        ("→ 횟수 하나로는 기준을 정하기 어렵다", "→ 횟수 하나로는 기준 설정 어려움"),
        ("그래서 ", "→ "), ("얼마나 완전히 감는지", "감는 정도(완전성)"), ("를 봐야 하지만,", " 확인 필요"),
        ("불완전 폐안은 지금까지 ", "단, 불완전 폐안 측정은 "), ("로만 측정", "에 의존")],
    5: [("’까지 넓힌다", "’까지 확장"), ("까지 넓힌다", "까지 확장"),
        ("분당 횟수만 센다", "분당 횟수만 측정"),
        ("진단 도구가 아니라, ", "진단 도구 아님 · "), ("측정해서 보여 주고 휴식을 권하는 도구", "측정 결과 제시 · 휴식 권고 도구")],
    6: [("얼굴 그물망을 그리는 실습에서 → 그 점으로 '깜빡임 판정'까지", "얼굴 그물망 그리기 실습 → 그 점으로 '깜빡임 판정'까지 확장")],
    7: [("EAR이 평소의 몇 %까지 내려갔는가로 완전/불완전을 나눈다", "평소 대비 EAR 감소 비율로 완전/불완전 구분"),
        ("평소 EAR은 사람마다 따로 잰다", "평소 EAR은 사람별로 측정")],
    8: [("잘라 ", "분할, "), ("센다", "집계"), ("으로 보여, ", "으로 인식 → ")],
    9: [("정규화하고,", "정규화,"), ("정했다", "결정")],
    10: [("자리를 비우거나 카메라가 느려도 숫자가 틀어지지 않게", "자리 비움 · 느린 카메라에도 수치 유지"),
         ("자리를 비우거나 카메라가 느려도 ", "자리 비움 · 느린 카메라에도 "), ("숫자가 틀어지지 않게", "수치 유지"),
         ("놓치면 멈추고,", "놓치면 일시정지,"), ("계산에서 뺌", "계산에서 제외")],
    12: [("가장 높고,", "가장 높음,"), ("보조 신호로", "보조 신호로 활용")],
    13: [("돌아오면 이어서", "복귀 시 재개"), ("종료하면 분석 화면", "종료 시 분석 화면")],
    14: [("측정 도구로서의 범위를 분명히 하고, 남은 검증을 정리", "측정 도구로서의 범위 명확화, 남은 검증 정리"),
         ("범위를 분명히 하고,", "범위 명확화,"), ("남은 검증을 정리", "남은 검증 정리")],
}

prs = Presentation(SRC)
log = []
for no, edits in EDITS.items():
    s = prs.slides[no - 1]
    for sh in s.shapes:
        tfs = [sh.text_frame] if sh.has_text_frame else (
            [c.text_frame for r in sh.table.rows for c in r.cells] if sh.has_table else [])
        for tf in tfs:
            for p in tf.paragraphs:
                for old, new in edits:
                    runs = p.runs
                    hit = next((r for r in runs if old in r.text), None)
                    if hit is not None:                     # 한 run 안에 있으면 서식 유지
                        hit.text = hit.text.replace(old, new); log.append((no, old)); continue
                    whole = "".join(r.text for r in runs)
                    if old in whole and runs:               # 여러 run 에 걸치면 첫 run 서식으로 합침
                        runs[0].text = whole.replace(old, new)
                        for r in runs[1:]:
                            r._r.getparent().remove(r._r)
                        log.append((no, old + " (합침)"))
prs.save(OUT)
for x in log:
    print(*x)
