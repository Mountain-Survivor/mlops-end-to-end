import joblib

model = joblib.load("iris_model.pkl")
predictions = model.predict([[5.1, 3.5, 1.4, 0.2]])
target_names = ["setosa", "versicolor", "virginica"]

print("예측 결과:", target_names[predictions[0]])