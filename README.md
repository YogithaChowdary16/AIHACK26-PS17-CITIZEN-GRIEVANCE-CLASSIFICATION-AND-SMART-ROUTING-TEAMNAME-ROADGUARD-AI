# SmartGrievance AI — Citizen Grievance Classification & Smart Routing System

An end-to-end public-sector AI platform for classifying, prioritizing, deduplicating, and routing citizen grievances in **English**, **Telugu (తెలుగు)**, **Romanized Telugu (Tenglish)**, and **Telugu-English code-mixed** text.

## Architecture & Tech Stack
- **Backend**: Python 3.12, FastAPI, SQLAlchemy, SQLite (PostgreSQL-ready via `DATABASE_URL`), Pydantic, APScheduler
- **Frontend**: React 18, Vite, Tailwind CSS v4, Recharts, Leaflet + OpenStreetMap
- **AI / ML (CPU-only)**:
  - TF-IDF (word + character n-grams) + Logistic Regression / Linear SVM benchmark
  - Unicode + Romanized Telugu language detector
  - Rule-based Urgency & Priority Engine (`Score = 40*S + 25*H + 15*I + 10*V + 10*T`) with critical safety overrides
  - Multilingual Sentence Transformers (`paraphrase-multilingual-MiniLM-L12-v2`) + FAISS similarity search (with TF-IDF fallback)

## Windows Setup Instructions

### 1. Backend Setup
```powershell
cd SmartGrievanceAI\backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
```

### 2. Train ML Models & Run Evaluations
```powershell
cd SmartGrievanceAI
.\backend\.venv\Scripts\python.exe scripts\generate_synthetic_dataset.py
.\backend\.venv\Scripts\python.exe scripts\train_and_evaluate.py
.\backend\.venv\Scripts\python.exe scripts\benchmark_duplicates.py
```

### 3. Start Backend Server
```powershell
cd SmartGrievanceAI\backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
API Docs: `http://127.0.0.1:8000/docs`

### 4. Start Frontend Server
```powershell
cd SmartGrievanceAI\frontend
npm.cmd install
npm.cmd run dev
```
Frontend URL: `http://localhost:5173`

### 5. Run Automated Tests
```powershell
cd SmartGrievanceAI\backend
.\.venv\Scripts\pytest.exe -v
```

## Demo Credentials (Development Only)
> **Warning**: Never use these credentials in production.

| Role | Email | Password |
| :--- | :--- | :--- |
| **Citizen** | `citizen@example.com` | `Citizen@123` |
| **Municipal Officer** | `officer.municipal@smartgrievance.gov.in` | `Officer@123` |
| **Admin** | `admin@smartgrievance.gov.in` | `Admin@123` |
