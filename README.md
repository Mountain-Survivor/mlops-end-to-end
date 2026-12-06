# mlops-end-to-end

scikit-learn으로 학습한 Iris 분류 모델을 FastAPI로 서빙하는 실습 프로젝트다. 동기 예측 API와 Redis 작업 큐를 이용한 비동기 예측 API를 제공한다. Docker Compose로 API, Redis, Worker를 함께 실행한다.

## 첫 모델 학습·평가

- 데이터: scikit-learn 내장 Iris 데이터, 150개·입력 특성 4개
- 목표: 꽃 종류 3개 분류
- 분할: 학습 120개 / 평가 30개, 계층화 분할
- 분할 및 모델 random_state: 42
- 모델: DecisionTreeClassifier
- 평가 정확도: 0.933 (28/30)
- 한계: 단일 데이터 분할의 결과이며, 다른 데이터에서의 성능을 보장하지 않음

`train.py`는 학습한 모델을 `joblib`으로 `iris_model.pkl`에 저장한다. `predict.py`는 저장한 모델을 다시 불러와 단건 예측을 확인한다.

## 구성과 요청 흐름

```mermaid
sequenceDiagram
    participant Client as 클라이언트
    participant API as FastAPI
    participant Redis
    participant Worker
    Client->>API: POST /jobs
    API->>Redis: RPUSH prediction_jobs
    API-->>Client: 202 Accepted, job_id
    Worker->>Redis: BLPOP prediction_jobs
    Redis-->>Worker: 작업 전달
    Worker->>Worker: 꽃 종류 예측
    Worker->>Redis: 작업 ID별 결과 저장
    Client->>API: GET /jobs/{job_id}
    API->>Redis: 작업 ID로 결과 조회
    API-->>Client: 200 OK, 예측 결과
```

| 파일 | 역할 |
| --- | --- |
| `train.py` | 모델 학습·평가 및 파일 저장 |
| `predict.py` | 저장한 모델의 단건 예측 확인 |
| `app.py` | 입력 검증, 동기 예측, 작업 등록 및 결과 조회 |
| `worker.py` | 큐의 작업을 꺼내 모델로 예측하고 결과 저장 |
| `requirements.txt` | 파이썬 의존성 버전 고정 |
| `Dockerfile`, `.dockerignore` | Python 3.14.4 기반 이미지 빌드 및 빌드 제외 대상 설정 |
| `compose.yaml` | API, Redis, Worker 실행 및 네트워크 구성 |

API는 `RPUSH`로 큐 뒤에 작업을 넣고, Worker는 `BLPOP`으로 앞에서 꺼낸다. 덕분에 API는 예측 완료를 기다리지 않고 작업 ID를 반환할 수 있다. Worker는 시작할 때 모델을 한 번 불러오고, 결과를 `prediction_result:<job_id>` 키에 저장한다. Redis는 Compose 네트워크 안에서 접속하고, API는 호스트의 `127.0.0.1:8001`에 연결한다.

## 로컬 실행

프로젝트 루트에서 실행한다. Docker와 Docker Compose가 필요하다. `iris_model.pkl`이 프로젝트 루트에 없다면 Python 3.14 환경에서 먼저 모델을 생성한다.

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python train.py
```

세 서비스를 실행하고 API 상태를 확인한다. `docker compose ps`에서 Redis는 `healthy`, API와 Worker는 `Up` 상태가 된다.

```bash
docker compose up -d --build
docker compose ps
curl -i http://127.0.0.1:8001/health
```

### 비동기 예측 요청

`features`에는 꽃받침 길이, 꽃받침 너비, 꽃잎 길이, 꽃잎 너비를 순서대로 센티미터 단위로 넣는다.

```bash
curl -i http://127.0.0.1:8001/jobs \
  -H 'Content-Type: application/json' \
  -d '{"features": [5.1, 3.5, 1.4, 0.2]}'
```

`202 Accepted` 응답 본문의 `job_id`를 복사하고, 아래 명령의 `JOB_ID`를 그 값으로 바꿔 조회한다.

```bash
curl -i http://127.0.0.1:8001/jobs/JOB_ID
```

완료된 작업은 `200 OK`와 아래 응답을 반환한다. 등록 직후 `404`가 나오면 잠시 뒤 같은 ID로 다시 조회한다.

```json
{"status":"completed","prediction":"setosa"}
```

실습 환경을 중지하려면 `docker compose stop`을 실행한다.

## 검증 결과

| 확인 항목 | 관찰한 결과 |
| --- | --- |
| `GET /health` | `200 OK`, `{"status":"ok"}` |
| `POST /predict`에 특성 4개 전달 | `200 OK`, `{"prediction":"setosa"}` |
| `POST /predict`에 특성 3개 또는 숫자로 변환할 수 없는 값 전달 | 각각 `too_short`, `float_parsing` 오류 |
| API 컨테이너에서 `redis:6379`로 `PING` 전송 | `+PONG` |
| `POST /jobs`로 작업 등록 | `202 Accepted`, 응답과 큐 항목의 작업 ID 일치 |
| Compose에서 새 작업을 등록한 뒤 같은 ID로 조회 | Worker가 자동 처리하고 `200 OK`, `completed`, `setosa` 반환 |
| 존재하지 않는 작업 ID 조회 | `404 Not Found` |

## 장애 대응 기록

- **증상** — 작업 등록은 `202`였지만 약 1분 27초 뒤 결과 조회도 `404`였다.
- **진단** — Worker는 `Exited (1)` 상태였고, 로그에는 `BLPOP` 중 `Timeout reading from redis:6379` 오류가 남았다. 작업은 Redis 큐에 남아 있었다. `BLPOP`의 대기 시간과 redis-py 8.2.0의 기본 소켓 읽기 제한이 모두 5초여서 클라이언트가 Redis의 빈 응답을 받기 전에 타임아웃이 날 수 있었다.
- **수정** — Worker의 `socket_timeout`을 10초로 설정하고 `BLPOP` 대기 시간은 5초로 유지했다. Worker 이미지를 다시 빌드해 실행했다.
- **복구 확인** — Worker가 35초 이상 실행 중이었고, 큐에 남아 있던 작업도 `200 OK`와 `setosa`를 반환했다. 이후 등록한 새 작업도 자동 처리됐다.

## 현재 한계

- 결과 키는 예측이 끝난 뒤 생긴다. 처리 중인 작업과 존재하지 않는 작업을 조회하면 모두 `404`를 반환한다.
- `BLPOP`은 작업을 가져올 때 큐에서 제거한다. Worker가 작업을 가져간 뒤 결과를 저장하기 전에 종료되면 그 작업은 자동으로 재시도되지 않는다.