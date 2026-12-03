# ClientPulse Analytics — Backend (`BACKENED`)

FastAPI backend backed by **PostgreSQL** (SQLAlchemy 2.x + Alembic), Scikit-learn churn prediction pipelines, and local/GCS file object storage.

## Prerequisites

- Python 3.11+
- PostgreSQL 15+ (via `docker compose up -d postgres` or local PostgreSQL installation)

## Local Development Setup (Windows 11 PowerShell)

```powershell
# 1. Start PostgreSQL from project root (or use a local PostgreSQL server)
docker compose up -d postgres

# 2. Configure & run backend
cd BACKENED
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Update DATABASE_URL in .env to match your PostgreSQL credentials

# 3. Apply Alembic migrations
alembic upgrade head

# 4. Start FastAPI (--reload-dir app avoids watching .venv for fast restarts)
uvicorn app.main:app --reload --reload-dir app --host 127.0.0.1 --port 8000
```

## Optional Demo Seeding

```powershell
python scripts/seed_demo.py
```

## Running Tests

```powershell
cd BACKENED
.\.venv\Scripts\pytest.exe -v
```

## API Endpoints

- **Health & Settings**: `GET /api/health`, `GET /api/settings/status`, `PUT /api/settings/preferences`
- **Datasets**: `POST /api/datasets/upload`, `POST /api/datasets/demo`, `GET /api/datasets`, `GET /api/datasets/{dataset_id}`, `GET /api/datasets/{dataset_id}/preview`, `POST /api/datasets/{dataset_id}/validate`, `DELETE /api/datasets/{dataset_id}`
- **Customers**: `GET /api/customers`, `POST /api/customers`, `GET/PUT/DELETE /api/customers/{customer_id}`
- **Analytics**: `GET /api/dashboard/summary`, `GET /api/analytics/overview`, `GET /api/analytics/churn`, `GET /api/analytics/segments`
- **ML & Predictions**: `POST /api/models/train`, `GET /api/models`, `GET /api/models/training-runs`, `GET /api/models/{model_id}/metrics`, `POST /api/predictions/single`, `POST /api/predictions/batch`, `GET /api/predictions/history`, `GET /api/predictions/{prediction_id}`, `GET /api/predictions/{prediction_id}/export`
- **Retention**: `GET /api/retention/insights`

Interactive Swagger UI: `http://127.0.0.1:8000/docs`
