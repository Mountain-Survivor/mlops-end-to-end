# mlops-end-to-end

## 첫 모델 학습·평가

- 데이터: scikit-learn 내장 Iris 데이터, 150개·입력 특성 4개
- 목표: 꽃 종류 3개 분류
- 분할: 학습 120개 / 평가 30개, 계층화 분할
- 분할 및 모델 random_state: 42
- 모델: DecisionTreeClassifier
- 평가 정확도: 0.933 (28/30)
- 한계: 단일 데이터 분할의 결과이며, 다른 데이터에서의 성능을 보장하지 않음