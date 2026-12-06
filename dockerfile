FROM python:3.14.4-slim-bookworm
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY app.py iris_model.pkl ./
CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
COPY app.py iris_model.pkl worker.py ./
COPY app.py iris_model.pkl worker.py model_metadata.json ./
