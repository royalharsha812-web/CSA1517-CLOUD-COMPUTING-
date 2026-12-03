# ClientPulse Analytics — Deployment Guide

The repository keeps the mandatory folder names:
- `BACKENED/` — FastAPI + PostgreSQL (SQLAlchemy 2.x + Alembic) + Scikit-learn ML API
- `FRONTENED/` — React + Vite + Tailwind CSS static SPA

---

## Option 1: Render (All-in-One Managed PostgreSQL + Backend + Frontend)

A ready-to-use Blueprint is included in `render.yaml`.

1. Push this repository to GitHub.
2. In [Render Dashboard](https://dashboard.render.com/), click **New → Blueprint** and select your repository.
3. Render provisions:
   - `clientpulse-db` (PostgreSQL)
   - `clientpulse-backend` (FastAPI web service in `BACKENED/`, runs `alembic upgrade head` automatically before starting Uvicorn)
   - `clientpulse-frontend` (Static site in `FRONTENED/`, includes `/* -> /index.html` SPA rewrite)
4. After first deploy, set the two cross-service environment variables:
   - On `clientpulse-frontend`: `VITE_API_BASE_URL` = `https://<your-backend>.onrender.com` (then trigger **Manual Deploy → Clear build cache & deploy** so Vite embeds the URL).
   - On `clientpulse-backend`: `CORS_ORIGINS` = `https://<your-frontend>.onrender.com`.

> Note: Render's free web service filesystem is ephemeral across restarts. For persistent CSV/model storage in production, configure `STORAGE_PROVIDER=gcs` with a Google Cloud Storage bucket.

---

## Option 2: Netlify or Vercel (Frontend) + Hosted PostgreSQL & FastAPI (Backend)

> **Important Netlify Limitation:** Netlify serves static sites (`FRONTENED/`) and Node.js/Go/Edge serverless functions—it **cannot** natively run a long-lived Python FastAPI + Scikit-learn (`pandas`, `numpy`, `scikit-learn`) server or host a PostgreSQL server inside Netlify alone. To deploy with Netlify, host `FRONTENED/` on **Netlify** (configured via `netlify.toml`) and host `BACKENED/` + **PostgreSQL** on **Render**, **Railway**, or **Google Cloud Run**.

### Backend (`BACKENED/`)
Deploy `BACKENED/` to Render, Railway, or Google Cloud Run with:
- Build: `pip install -r requirements.txt` (or `BACKENED/Dockerfile`)
- Start: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Env vars:
  - `APP_ENV=production`
  - `DATABASE_URL=postgresql+psycopg://<user>:<password>@<host>:5432/<db>` (`postgres://...` and `postgresql://...` are also auto-normalized)
  - `CORS_ORIGINS=https://<your-site>.netlify.app` (or `https://<your-app>.vercel.app`)
  - `STORAGE_PROVIDER=local` (or `gcs` with `GCS_BUCKET_NAME` & `GCP_PROJECT_ID`)

### Frontend (`FRONTENED/`) on Netlify (Git Auto-Deploy)
1. In [Netlify](https://app.netlify.com/), click **Add new site → Import an existing project** and connect your GitHub repository.
2. Netlify automatically reads `netlify.toml` (`base = "FRONTENED"`, `command = "npm ci && npm run build"`, `publish = "dist"`).
3. Under **Site configuration → Environment variables**, add:
   - `VITE_API_BASE_URL=https://<your-backend-domain>` (no trailing slash)
4. Trigger **Deploy site** (and ensure `CORS_ORIGINS` on your backend matches `https://<your-site>.netlify.app`).

### Frontend (`FRONTENED/dist`) on Netlify Drop (Manual Folder Drag-and-Drop)
> **Important:** Never drag-and-drop the root `CLOUD CAP` folder or raw `FRONTENED` source folder onto Netlify Drop—Netlify Drop does not run `npm run build` or execute `BACKENED/` Python code.
1. Deploy `BACKENED/` + PostgreSQL first (e.g., Render / Railway / Cloud Run) to get your live backend URL.
2. Run:
   ```powershell
   .\FRONTENED\prepare_netlify_drop.ps1 -BackendUrl "https://<your-backend-domain>"
   ```
3. Drag and drop **only `FRONTENED/dist`** onto [Netlify Drop](https://app.netlify.com/drop). It already includes `index.html`, `assets/`, and `_redirects` for React Router.
4. Set `CORS_ORIGINS=https://<your-netlify-site>.netlify.app` on your deployed backend.

### Frontend (`FRONTENED/`) on Vercel
1. Import the repo in **Vercel** and set **Root Directory** to `FRONTENED`.
2. `FRONTENED/vercel.json` is already configured for React Router SPA rewrites.
3. Add environment variable:
   - `VITE_API_BASE_URL=https://<your-backend-domain>`
4. Deploy.

---

## Option 3: Google Cloud Run + PostgreSQL + Google Cloud Storage

1. Provision a PostgreSQL instance (Cloud SQL for PostgreSQL or hosted PostgreSQL) and a private GCS bucket.
2. From the project root, run `BACKENED/scripts/deploy_cloud_run.ps1`:
   ```powershell
   .\BACKENED\scripts\deploy_cloud_run.ps1 `
     -ProjectId "your-gcp-project-id" `
     -BucketName "your-clientpulse-bucket" `
     -DatabaseUrl "postgresql+psycopg://user:password@host:5432/clientpulse_db" `
     -FrontendOrigin "https://your-frontend-domain"
   ```
3. `BACKENED/Dockerfile` uses `BACKENED/.dockerignore`, runs `alembic upgrade head` via `BACKENED/entrypoint.sh`, and binds Uvicorn to `0.0.0.0:$PORT`.
4. Deploy `FRONTENED/` to Cloud Run (using `FRONTENED/Dockerfile` + `FRONTENED/nginx.conf` with `--port 80` or `PORT=8080`), Firebase Hosting, or Vercel.

---

## Option 4: Full Docker Compose Stack

```powershell
docker compose up --build -d
```
- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`
- PostgreSQL: `127.0.0.1:5432` (persisted in `postgres_data` Docker volume)

