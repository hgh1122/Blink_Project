"""5번 슬라이드 글자색 검은색 통일 (번호 01/02/03 강조색은 유지)."""
import sys
from pptx import Presentation
from lxml import etree
A='http://schemas.openxmlformats.org/drawingml/2006/main'
p=Presentation(sys.argv[1]); s=p.slides[4]
for sh in s.shapes:
    if sh.name in ('goal-text','Content Placeholder 2'):
        for r in sh._element.iter(f'{{{A}}}r'):
            rPr=r.find(f'{{{A}}}rPr')
            if rPr is None: rPr=etree.SubElement(r,f'{{{A}}}rPr'); r.insert(0,rPr)
            c=rPr.find(f'{{{A}}}solidFill/{{{A}}}srgbClr')
            if c is not None and c.get('val')=='8FADD1': continue
            for f in rPr.findall(f'{{{A}}}solidFill'): rPr.remove(f)
            f=etree.Element(f'{{{A}}}solidFill'); etree.SubElement(f,f'{{{A}}}srgbClr').set('val','000000')
            # solidFill은 ln 뒤, latin 앞 위치
            ln=rPr.find(f'{{{A}}}ln'); rPr.insert(list(rPr).index(ln)+1 if ln is not None else 0, f)
p.save(sys.argv[2])
