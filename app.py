from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import joblib
import json
from uuid import uuid4
from redis import Redis

class PredictRequest(BaseModel):
    features: list[float] = Field(min_length=4, max_length=4)


app = FastAPI()

redis_client = Redis(host="redis", port=6379)

model = joblib.load("iris_model.pkl")
target_names = ["setosa", "versicolor", "virginica"]

@app.post("/predict")
def predict(request: PredictRequest):
    features = [request.features]
    predictions = model.predict(features)
    predicted_class = target_names[predictions[0]]
    return {"prediction": predicted_class}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/jobs", status_code=202)
def create_job(request: PredictRequest):
    job_id = str(uuid4())
    job_data = {"job_id": job_id, "features": request.features, "status": "pending"}
    redis_client.rpush("prediction_jobs", json.dumps(job_data))
    return {"job_id": job_id}

@app.get("/jobs/{job_id}")
def get_job_status(job_id: str):
    result_key = f"prediction_result:{job_id}"
    result_data = redis_client.get(result_key)
    if result_data is None:
        raise HTTPException(status_code=404, detail="Job not found or not completed yet")
    return json.loads(result_data)

with open("model_metadata.json", encoding="utf-8") as file:
    model_metadata = json.load(file)

@app.get("/model")
def get_model_metadata():
    return model_metadata
