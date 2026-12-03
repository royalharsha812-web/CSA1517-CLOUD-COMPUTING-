# ClientPulse Analytics — Frontend (`FRONTENED`)

React + Vite + Tailwind CSS + Recharts SaaS dashboard for customer relationship analytics and churn prediction.

## Local Development Setup (Windows 11)

```powershell
cd FRONTENED
npm install
Copy-Item .env.example .env
npm run dev
```

Application URL: `http://localhost:5173`

## Quality & Build Commands

```powershell
npm run lint
npm test
npm run build
```

## Environment Variables

- `VITE_API_BASE_URL`: Base URL of the FastAPI backend (default: `http://127.0.0.1:8000`).

