# 함정 가스터빈 압축기 예지보전 (PdM)

함정 추진용 가스터빈의 센서 데이터로 **압축기 열화 계수**(GT Compressor decay state coefficient)를 예측하고, 결과를 Streamlit 대시보드로 보여주는 프로젝트입니다.

## 파일 구성

| 파일 | 설명 |
| --- | --- |
| `navy.ipynb` | 데이터 탐색, 전처리, 모델 비교와 튜닝, 가설 검증 |
| `app.py` | 센서값을 입력해 열화 상태를 진단하는 대시보드 |
| `navy_data.csv` | 분석 데이터 (11,934행 × 19열) |
| `requirements.txt` | 패키지 목록 |
| `발표보고서(PPT).pptx` | 프로젝트 발표 보고서 |
| `하지훈_구동영상.mp4` | 노트북 실행과 대시보드 구동 영상 (3분 14초) |

## 데이터 출처

The Devastator. (2020). *Predictive Maintenance: Naval Vessel Condition* [Data set]. [Kaggle](https://www.kaggle.com/datasets/thedevastator/improving-naval-vessel-condition-through-machine)

## 실행 방법

Python 3.13에서 작성했습니다.

```bash
pip install -r requirements.txt
```

1. `navy.ipynb`를 처음부터 끝까지 실행합니다. 학습된 모델이 `best_rf_model.pkl`로 저장됩니다. (저장소에는 모델 파일이 없습니다.)
2. 대시보드를 실행합니다.

```bash
streamlit run app.py
```

## 분석 과정

1. **변수 선택**: 식별자(`index`)와 값이 일정한 변수(T1, P1)를 제외했습니다.
2. **변수 통합**: 상관계수가 1.0인 좌현·우현 프로펠러 토크를 평균 하나로 합쳤습니다.
3. **학습/테스트 분리**: 8:2로 나눴습니다.
4. **모델 비교와 튜닝**: 5개 회귀 모델을 비교한 뒤, Lasso와 Random Forest를 5-Fold 교차 검증으로 튜닝했습니다.

## 결과

테스트 데이터 기준 성능입니다.

| 모델 | RMSE | R² |
| --- | --- | --- |
| **Random Forest (튜닝)** | **0.000880** | **0.9964** |
| Random Forest | 0.000898 | 0.9962 |
| Gradient Boosting | 0.003941 | 0.9278 |
| Linear Regression | 0.005844 | 0.8411 |
| Ridge | 0.006688 | 0.7919 |
| Lasso (튜닝) | 0.007386 | 0.7462 |
| Lasso | 0.014665 | -0.0004 |

### 가설 검증

- **압축기가 열화될수록 연료 소모와 터빈 온도가 올라간다.** 전체 데이터에서는 열화 계수와 연료 유량의 상관이 보이지 않습니다(r = -0.014, p = 0.135). 레버 위치를 9.3으로 고정하면 연료 유량(r = -0.824)과 터빈 출구 온도 T48(r = -0.929) 모두 강한 음의 상관을 보입니다. 열화 계수는 낮을수록 상태가 나쁩니다.
- **토크는 열화 상태와 선형 상관이 없다.** 열화 계수와 토크(GTT)의 상관계수는 0.003(p = 0.745)입니다.

## 대시보드 진단 기준

| 예측 열화 계수 | 상태 |
| --- | --- |
| 0.990 이상 | 최상 |
| 0.980 이상 0.990 미만 | 정상 |
| 0.980 미만 | 불량 |
