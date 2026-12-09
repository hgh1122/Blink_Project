import copy, sys
from pptx import Presentation
prs = Presentation(sys.argv[1])


def bold_phrase(p, phrase):
    for r in p.runs:
        if phrase in r.text and len(p.runs) >= 1:
            a, b = r.text.split(phrase, 1)
            r.text = a
            mid = copy.deepcopy(r._r); mid.find('{http://schemas.openxmlformats.org/drawingml/2006/main}t').text = phrase
            end = copy.deepcopy(r._r); end.find('{http://schemas.openxmlformats.org/drawingml/2006/main}t').text = b
            r._r.addnext(mid); mid.addnext(end)
            mid.find('{http://schemas.openxmlformats.org/drawingml/2006/main}rPr').set('b', '1')
            return True
    return False


def para(no, contains):
    s = prs.slides[no - 1]
    for sh in s.shapes:
        if sh.has_text_frame:
            for p in sh.text_frame.paragraphs:
                if contains in "".join(r.text for r in p.runs):
                    return p


# 4번 글머리 2번째 줄 다듬기
p = para(4, "사람마다 횟수 차이가")
p.runs[0].text = "사람마다 횟수 차이가 큼, 불완전 폐안 측정은 전용 장비에 의존"
for r in p.runs[1:]:
    r._r.getparent().remove(r._r)
# 합치면서 빠진 굵게 다시
for no, key, ph in [(5, "까지 확장", "‘얼마나 완전히’"), (7, "감소 비율로", "완전/불완전"),
                    (10, "수치 유지", "수치 유지"), (13, "분석 화면", "분석 화면"), (14, "남은 검증 정리", "남은 검증 정리")]:
    p = para(no, key)
    print(no, bold_phrase(p, ph), "".join(r.text for r in p.runs))
prs.save(sys.argv[2])
