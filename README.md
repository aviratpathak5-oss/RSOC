# 🔐 API Security Scanner

Automated API vulnerability detection platform. Scans APIs for authentication, authorization, injection, and data exposure flaws.

## Prerequisites

- **Python 3.11+** with pip
- **Node.js 18+** with npm
- (Optional) Docker & Docker Compose

## Quick Start

### Backend

```bash
cd api-scanner/backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Backend runs at `http://localhost:8000`. API docs at `http://localhost:8000/docs`.

### Frontend

```bash
cd api-scanner/frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173`.

### Docker

```bash
cd api-scanner
docker-compose up --build
```

Backend: `http://localhost:8000` | Frontend: `http://localhost:3000`

## Demo Scan

1. Open the frontend in your browser
2. Click **"Try Demo Scan"** on the homepage
3. View 12 pre-seeded findings across multiple vulnerability categories

Or via API:
```bash
curl http://localhost:8000/api/demo
```

## Scanner Modules

| Module | What It Tests |
|--------|--------------|
| **AuthTester** | No-auth access, invalid tokens, JWT alg:none, API keys in URL, HTTP vs HTTPS |
| **AuthZChecker** | BOLA (object-level), BFLA (function-level), IDOR parameter tampering |
| **RateLimitChecker** | Missing rate limits, brute force on auth endpoints, pagination limits |
| **DataExposureChecker** | PII in responses (SSN, credit cards, passwords), verbose errors, missing security headers, mass assignment |
| **InjectionTester** | SQL injection, reflected XSS, path traversal, SSRF, server-side template injection |

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/scan` | Submit a new scan |
| `POST` | `/api/scan/upload` | Upload OpenAPI spec file |
| `GET` | `/api/scan/{jobId}` | Get scan status + findings |
| `GET` | `/api/scans` | List recent scans |
| `DELETE` | `/api/scan/{jobId}` | Delete a scan |
| `GET` | `/api/demo` | Create demo scan |
| `GET` | `/api/report/{jobId}?format=json` | JSON report |
| `GET` | `/api/report/{jobId}?format=pdf` | PDF report download |

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy (async), httpx, reportlab
- **Frontend**: React 18, Vite, React Router, Axios
- **Database**: SQLite (via aiosqlite)
