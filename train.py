from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score
from sklearn.datasets import load_iris
import joblib
import json

iris = load_iris()

print("입력 데이터 크기:", iris.data.shape)
print("입력 항목:", iris.feature_names)
print("정답 종류:", iris.target_names)
print("첫 번째 입력:", iris.data[0])
print("첫 번쨰 정답:", iris.target[0])

X_train, X_test, y_train, y_test = train_test_split(
    iris.data, 
    iris.target, 
    test_size=0.2, 
    random_state=42,
    stratify=iris.target,
)

model = DecisionTreeClassifier(random_state=42)
model.fit(X_train, y_train)

predictions = model.predict(X_test)

print("예측 결과:", predictions)
print("실제 정답:", y_test)

accuracy = accuracy_score(y_test, predictions)
print(f"평가 정확도: {accuracy:.3f}")

print("학습 입력:", X_train.shape)
print("평가 입력:", X_test.shape)
print("학습 정답:", y_train.shape)
print("평가 정답:", y_test.shape)

joblib.dump(model, "iris_model.pkl")
metadata = {
    "model_version": "v1",
    "model_file": "iris_model.pkl",
    "dataset": "iris",
    "model_type": "DecisionTreeClassifier",
    "random_state": 42,
    "train_samples": len(X_train),
    "test_samples": len(X_test),
    "accuracy": accuracy
}
with open("model_metadata.json", "w", encoding="utf-8") as file:
    json.dump(metadata, file, indent=2)
