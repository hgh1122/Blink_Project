# 선행 연구와 차별점 (발표용)

> 배경 논문 4편의 자세한 정리와 주의점: `docs/papers.md` (12-08 초록 재확인)

> 진단 표현 금지: 아래 연구는 "참고값"과 "왜 완전성까지 보는가"의 근거로만 쓴다. "몇 회 이상이면 안전" 같은 기준은 검증된 것이 없다.

## 1. 배경 근거

| 연구 | 내용 (발표에 쓸 핵심) | 우리 프로젝트와의 연결 |
|---|---|---|
| Chu, Rosenfield, Portello. *Blink patterns: reading from a computer screen versus hard copy.* Optom Vis Sci 2014;91(3):297-302 | 화면/종이로 20분 읽기(25명). 분당 깜빡임 14.9 vs 13.6회로 차이 없음(p=0.58), **불완전 비율 7.02% vs 4.33%로 화면이 높음(p=0.02)**. 단, 증상 점수와 불완전 비율의 상관은 유의하지 않음 | 횟수만으로는 화면 사용의 차이를 못 잡음 → 불완전 비율을 같이 봄. 상관 없음 결과도 정직하게 언급 |
| Portello, Rosenfield, Chu. *Blink rate, incomplete blinks and computer vision syndrome.* Optom Vis Sci 2013;90(5):482-7 | 21명, 컴퓨터로 15분 읽기. 증상은 깜빡임 감소와 관련, **깜빡임의 완전성도 그만큼 중요할 수 있음** | 프로젝트 동기 그 자체 |
| Argilés, Cardona, Pérez-Cabré, Rodríguez. *Blink rate and incomplete blinks in six different controlled hard-copy and electronic reading conditions.* IOVS 2015;56(11):6679-85 | 모든 읽기 조건에서 깜빡임 감소, **전자 화면 읽기에서만 불완전 비율 증가**. 중앙값: 기준 15.5회/14.5%, PC 100% 6.5회/9% | 참고값 범위(분당 약 6~15회, 불완전 약 7~15%) |
| Jie 외. *Evaluation of incomplete blinking as a measurement of dry eye disease.* (2019) | 안구건조 환자 58안(LipiView). 불완전 깜빡임이 TBUT 감소, OSDI 증가, 마이봄샘 소실과 관련 | "왜 불완전이 중요한가" |
| *Real-Time Blink Detection as an Indicator of Computer Vision Syndrome in Real-Life Settings.* IJERPH 2023;20(5):4569 | 웹캠으로 실생활 깜빡임 측정(11명). 깜빡임 1회 증가당 CVS 점수 1.26 감소 | **가장 가까운 선행 연구** → 아래 차별점 |

## 1-1. 비교한 최신 모델
- Fodor, Fenech, Lőrincz. *BlinkLinMulT: Transformer-Based Eye Blink Detection.* J. Imaging 2023;9(10):196. 코드·가중치 MIT (github.com/fodorad/BlinkLinMulT, huggingface.co/fodorad/blink_detection). 7개 공개 데이터로 학습한 깜빡임 전용 딥러닝 모델 → 우리와 같은 데이터·조건으로 직접 돌려 비교 (`results.md` 1-8).

## 2. 가장 가까운 선행 연구와의 차이

| | IJERPH 2023 (HealthyRoad) | 우리 |
|---|---|---|
| 지표 | 분당 횟수만 | 분당 횟수 **+ 불완전 비율** |
| 깜빡임 정의 | 두 눈이 0%(완전히 감김)일 때만 → 불완전은 셀 수 없음 | 깊이(최소 EAR ÷ 기준값)로 완전/불완전 구분 (X = 35%) |
| 검출 정확도 검증 | 보고 없음 | 공개 데이터 3종에서 정밀도·재현율 (Eyeblink8 F1 0.926, Talking Face 0.948, GRID 7명 0.993) |
| 사람별 차이 | 다루지 않음 | 개인 기준값 보정, 사람마다 불완전 경계가 다름(0.30~0.40) 분석 |
| 오검출·누락 처리 | 언급 없음 | 닫힘 속도 필터(v3, Eyeblink8 잘못 잡음 28 → 12), 연속 깜빡임 분할(v4, 재현율 0.80 → 0.99) |
| fps | 4~30fps (기기마다 다름) | 25~30fps, 처리 약 75 FPS(클라우드 CPU) |

**한 줄 요약:** 기존 연구는 횟수만 셌고 정확도 검증이 없었다 → 우리는 **완전성까지** 재고, **공개 데이터로 정확도를 검증**했다.

## 3. 알림 기준(D4) 근거 — 가정
- 참고값: 화면 읽기 중 분당 약 6~15회, 불완전 약 7~15% (Chu 2014, Argilés 2015).
- 제안: 최근 5분 **분당 8회 미만** 또는 **불완전 20% 이상**이면 "잠시 눈을 쉬세요" + 시작 때 잰 **본인 평소 값 대비 악화**를 함께 봄.
- 한계: 논문의 "불완전"은 간섭계·적외선 시선 추적기 기준, 우리는 EAR 35% 기준 → 숫자를 그대로 비교할 수 없음. 그래도 GRID에서 우리가 잰 불완전 비율 ≈ 8%(34/427)는 논문 범위 안.

## 4. 데이터셋 출처 (슬라이드에 표기)
- Talking Face Video — FGNet.
- Eyeblink8 — Fogelton & Benesova, GPL3.
- The Grid audio-visual speech corpus — Cooke, Barker, Cunningham, Shao (2006), Zenodo record 3625687, **CC BY 4.0**.
- 얼굴 랜드마크: MediaPipe Face Landmarker (Google, Apache 2.0).
