# 대물 품목 분석 대시보드

품목별 규격 분석 및 연도별 매출 시뮬레이션 대시보드

## 기능
- 품목 유형별 평균 CBM, 중량, 시공비 분석
- 센터별 품목 설치수량 및 시공비 현황
- 월별 설치 추이 분석
- 연도별 매출 시뮬레이션

## 로컬 실행 방법

```bash
pip install -r requirements.txt
streamlit run dashboard_v2.py
```

## 필요한 데이터 파일
- 대물품목_분석결과.xlsx
- 25년 지역별 판매수량.xlsx
- 브랜드별 대물 품목.xlsx
- 서비스센터별 담당지역.xlsx
