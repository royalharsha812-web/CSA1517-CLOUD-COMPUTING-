# ClientPulse Analytics — Advanced Customer Relationship Analytics & Churn Prediction System Using Cloud Computing

ClientPulse Analytics is a full-stack decision-support SaaS platform backed by **PostgreSQL** (SQLAlchemy 2.x + Alembic). Users can upload customer CSV datasets, validate schema and data quality, explore customer relationship analytics, train reproducible Scikit-learn churn prediction models, score churn probabilities with factor explanations, and review rule-based retention insights.

> **Decision-Support Notice:** Machine-learning churn probabilities are statistical estimates derived from historical patterns, not guaranteed outcomes. Rule-based retention insights are operational heuristics clearly separated from ML scores.

---

## Architecture Overview

```mermaid
flowchart LR
    User["Business Analyst"] --> UI["React + Vite + Tailwind UI (FRONTENED)"]
    UI -->|REST API| API["FastAPI API Routes (BACKENED)"]
    API --> Service["Services & ML Pipeline (Scikit-learn + Joblib)"]
    Service --> Repo["SQLAlchemy 2.x PostgresRepository"]
    Repo --> PG[("PostgreSQL Primary Database")]
    Service --> Storage{"StorageService"}
    Storage -->|STORAGE_PROVIDER=local| LocalFS["Local uploads/ & artifacts/"]
    Storage -->|STORAGE_PROVIDER=gcs| GCS["Google Cloud Storage (Optional)"]
```

---

## PostgreSQL Schema Overview

Schema is managed by Alembic (`BACKENED/alembic/versions/`):

1. **`users`**: Workspace profile and risk threshold preferences.
2. **`datasets`**: Uploaded dataset metadata, storage keys, column profiles (`JSONB`), mapping (`JSONB`), validation reports (`JSONB`).
3. **`customers`**: Customer profiles, searchable typed columns (`segment`, `contract_type`, `tenure_months`, `monthly_charges`, `risk_score`, `risk_level`), and flexible `attributes` (`JSONB`).
4. **`model_metadata`**: Versioned Scikit-learn model metadata, feature schemas (`JSONB`), metrics (`JSONB`), feature importances (`JSONB`), and artifact storage keys.
5. **`training_runs`**: Model training run history, configuration, and metrics.
6. **`prediction_runs`** & **`predictions`**: Batch/single scoring runs, risk tier counts, individual churn probabilities, and top factors (`JSONB`).
7. **`retention_insights`**: Persisted rule-based retention recommendations.

---

## Local Development Setup (Windows 11)

### Prerequisites
- Python 3.11+
- Node.js 20+
- Docker Desktop (for `docker compose up -d postgres`) OR a local PostgreSQL 15+ server

### 1. Start PostgreSQL

**Option A — Docker Compose (Recommended):**
```powershell
docker compose up -d postgres
```

**Option B — Local PostgreSQL (`psql` / pgAdmin):**
```sql
CREATE USER clientpulse_user WITH PASSWORD 'CHANGE_ME';
CREATE DATABASE clientpulse_db OWNER clientpulse_user;
```
Update `DATABASE_URL` in `BACKENED/.env`.

### 2. Migrate & Start Backend

```powershell
cd BACKENED
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env

alembic upgrade head
uvicorn app.main:app --reload --reload-dir app --host 127.0.0.1 --port 8000
```
*(Or simply run `.\run_dev.ps1` inside `BACKENED`.)*

- Backend API: `http://127.0.0.1:8000`
- Swagger UI Docs: `http://127.0.0.1:8000/docs`

### 3. Start Frontend (Separate Terminal)

```powershell
cd FRONTENED
npm install
Copy-Item .env.example .env
npm run dev
```

- Web Application: `http://localhost:5173` (opens directly to the Overview dashboard)

---

## Testing Commands

```powershell
# Backend
cd BACKENED
.\.venv\Scripts\pytest.exe -v

# Frontend
cd FRONTENED
npm run lint
npm test
npm run build
```
