"""3번: '자주보다 끝까지 감는 것' — 왼쪽 실사 눈 3장(뜸/완전/불완전)+설명, 오른쪽 근거(막대 + 2줄)."""
import sys, importlib.util
from pptx import Presentation
from pptx.util import Inches
spec=importlib.util.spec_from_file_location('c','concise.py')
src,dst=sys.argv[1],sys.argv[2]
# concise.py의 헬퍼만 쓰기 위해 함수 정의 부분만 실행
code=open('concise.py').read().split('T,SUB=')[0].replace('src,dst=sys.argv[1],sys.argv[2]','src=dst=None').replace("prs=Presentation(src); S=prs.slides","")
ns={}; exec(code,ns)
prs=Presentation(src); s=prs.slides[2]
ns['drop'](s,lambda n:n in('chu2014-figure1','fig-label','circle-photo','photo-credit','source'))
ns['sub'](s,'많이 깜빡이는 것보다 **끝까지 감는 것**이 중요',
          '깜빡임은 눈꺼풀이 눈물막을 펴 주는 동작, 덜 감으면 일부만 덮임')
rows=[('eye_open.jpg','뜬 눈','평소 상태'),
      ('eye_full.jpg','완전히 감음','윗눈꺼풀이 눈 전체를 덮음'),
      ('eye_part.jpg','덜 감음 (불완전 폐안)','아래쪽이 덮이지 않은 채 다시 뜸')]
y=2.3
for f,lab,desc in rows:
    pic=s.shapes.add_picture(f,Inches(0.7),Inches(y),Inches(2.6),Inches(1.0)); pic.name='eye-'+f[4:8]
    ns['text'](s,3.5,y+0.12,3.0,0.8,[('h',lab),('t',desc)],'eye-label')
    y+=1.3
ns['caption'](s,0.7,y-0.15,2.6,'Talking Face 영상 (FGNet)')
# 오른쪽: 사용자 막대 그룹 축소 + 근거 2줄
g=[x for x in s.shapes if x.name=='그룹 3'][0]; ns['fit_w'](g,7.0,2.2,5.3)
gb=2.2+g.height/914400
ns['text'](s,7.0,gb+0.2,5.9,1.3,[('b',"'자주'보다 '완전히' 감는 깜빡임이 도움"),('b','눈물막 지표는 횟수보다 불완전 깜빡임과 관련')],'evidence')
src_lines=('Chu, Rosenfield & Portello (2014). Optom Vis Sci, 91(3), 297-302.  ·  '
           'Portello, Rosenfield & Chu (2013). Optom Vis Sci, 90(5), 482-487.  ·  Jie et al. (2019). The Ocular Surface (PMID 31152804).')
ns['caption'](s,0.18,7.2,12.9,src_lines,'source')
prs.save(dst)
