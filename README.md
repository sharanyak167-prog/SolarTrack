# SolarTrack — MESCOM HT Bill Energy Analytics
SolarTrack reads MESCOM HT electricity bills (PDF or image) with Google Gemini, validates extracted readings, lets staff review and verify, then calculates solar generation, grid import/export, net energy, and savings using exact `Decimal` arithmetic. Verified data powers an interactive dashboard and downloadable PDF reports.
**Stack:** Python 3.14, FastAPI, SQLAlchemy, SQLite (dev) / MySQL 8 (prod), Google Gemini API (`google-genai`), HTML/CSS/JS + Chart.js, ReportLab.
---
## Run SolarTrack (Already Set Up)
Open **Windows PowerShell** and run:
```powershell
cd D:\SolarTrack\solartrack
.\.venv\Scripts\Activate.ps1
cd backend
python -m uvicorn app.main:create_app --factory --reload
```
Then open **http://127.0.0.1:8000/** in your browser:
- **Web UI:** http://127.0.0.1:8000/
- **API Docs (Swagger):** http://127.0.0.1:8000/docs
- **Health Check:** http://127.0.0.1:8000/health
Press **Ctrl + C** in PowerShell to stop the server.
---
## First-Time Setup (Fresh Machine / After Unzipping)
### Prerequisites
- **Python 3.14** — confirm with `python --version`
- **Google Gemini API key** — get one at [aistudio.google.com](https://aistudio.google.com) *(optional if using `EXTRACTION_MODE=mock`)*
- **MySQL 8.0+** *(optional for dev; required for MySQL production)*
### 1. Create virtual environment & install dependencies