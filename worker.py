import joblib
import json
from redis import Redis


redis_client = Redis(host="redis", port=6379, decode_responses=True, socket_timeout=10)
model = joblib.load("iris_model.pkl")
target_names = ["setosa", "versicolor", "virginica"]

while True:
    item = redis_client.blpop("prediction_jobs", timeout=5)
    if item is not None:
        _, job_data = item
        job = json.loads(job_data)

        predicted_index = model.predict([job["features"]])[0]
        predicted_class = target_names[predicted_index]
        result = {"status": "completed", "prediction": predicted_class}

        result_key = f"prediction_result:{job['job_id']}"
        redis_client.set(result_key, json.dumps(result))
