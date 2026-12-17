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

Open PowerShell inside the `solartrack\` folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

> If PowerShell blocks script activation, run once:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
> ```

### 2. Configure `.env`

```powershell
Copy-Item .env.example .env
python -c "import secrets; print('JWT_SECRET_KEY=' + secrets.token_urlsafe(48))"
notepad .env
```

In `.env`:
- **Required:** `JWT_SECRET_KEY` (at least 32 characters — the server refuses to start without it).
- **Gemini:** `GEMINI_API_KEY=...` (or leave `EXTRACTION_MODE=mock` to test without an API key).
- **Optional Email Reset (SMTP):** Set `APP_BASE_URL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` (Gmail App Password or college SMTP), and `SMTP_FROM` to send real password-reset emails. If omitted, reset links are printed to the server terminal and admins can also generate reset links directly in **User Management**.

### 3. Start the server

```powershell
cd backend
python -m uvicorn app.main:create_app --factory --reload
```

### 4. Run the test suite

From the `solartrack\` root folder (not `backend\`):

```powershell
python -m pytest tests -v
```

---

## Authentication, Roles & Password Recovery

On first startup, SolarTrack seeds two initial accounts if none exist (`admin` with email `sjecsolartrack@gmail.com`, and `viewer`):

| Username | Role | Permissions |
|---|---|---|
| `admin` | `admin` | Full access: upload, review/edit/verify/delete bills, set savings rates, import backfill, manage users, generate reset links, create backups |
| `viewer` | `viewer` | Read-only access: view dashboard, inspect bills/rates, and download PDF reports |

> **Security features built in:**
> - Sign in with **Email (or Username)** + Password (with a **Show / Hide** toggle).
> - **Login rate limiting:** Locks for 5 minutes (`429`) after 5 failed attempts; login/user events are recorded in `audit_log`.
> - **Password policy:** Minimum 8 characters (up to 72 UTF-8 bytes).
> - **Self-service password change:** Any logged-in user can update their password via the top-right user menu (**🔑 Change Password**).
> - **Password recovery:** Users can request a 15-minute single-use link via **Forgot Password?**, or an admin can click **🔗 Reset Link** (or **Edit**) in **⚙️ Admin → 👥 User Management**.

---

## Staff Workflow

1. **Upload Bill:** Go to **Bills & Review** → **📤 Upload New Bill** (PDF, PNG, JPG up to 15 MB; specify page number for multi-page PDFs). Deleting a bill also cleans up its file record so the same file can be re-uploaded if needed.
2. **Side-by-Side Review & Verify:** Click **🔍 Review** on a bill. Compare extracted readings against the original bill on the left, fix any flagged errors, and click **✓ Verify Bill**.
3. **Enter Monthly Savings Rate:** Go to **Savings Rates** (admin only). Uploaded/verified bill months automatically appear as **Pending Rate** with an **Enter Rate** button (`₹ / kWh`). Rates are never defaulted or read from the bill.
4. **Dashboard & Charts:** Open **Dashboard** to see solar generation, grid import/export, consumption, partial/total savings (Indian `₹` formatting), and missing-month/rate warnings.
5. **Download PDF Report:** Go to **Reports & PDF**, choose a month or date range, optionally regenerate/edit the AI summary, and click **📥 Download Official PDF Report**.

---

## Energy Formulas (`docs/FORMULAS.md`)

All values come from ONE bill ("Previous Reading" is printed on that same bill). No rounding anywhere — all calculations use Python `Decimal`.

```text
a  solar_generated = (solar_present  - solar_prev)  * solar_constant  (100)
b  imported        = (import_present - import_prev) * meter_constant  (2000)
c  exported        = (export_present - export_prev) * meter_constant  (2000)
d  net_energy      = b - c
   total_consumed  = a + d
   savings (Rs)    = a * rate_per_unit   (entered by staff per month)
```

- **Mar-25 Faculty Answer Key:** `a=37102`, `b=77196`, `c=2610`, `d=74586`, `total=111688`, `savings=259714`
- **Six-monthly / Yearly totals:** Currently plain sums of monthly figures (pending faculty confirmation; easy to change in `backend/app/analytics/calculations.py`).

---

## MySQL 8.0+ Production Setup (Windows PowerShell)

If `mysql` is not recognized in PowerShell, add MySQL's `bin` folder to your PATH first:

```powershell
$env:Path += ";C:\Program Files\MySQL\MySQL Server 8.0\bin"
```

1. **Create database & user:**
   ```powershell
   mysql -u root -p
   ```
   ```sql
   CREATE DATABASE solar_monitor CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'solar'@'localhost' IDENTIFIED BY 'YourStrongPassword';
   GRANT ALL PRIVILEGES ON solar_monitor.* TO 'solar'@'localhost';
   FLUSH PRIVILEGES;
   EXIT;
   ```

2. **Load the schema (PowerShell syntax):**
   ```powershell
   Get-Content D:\SolarTrack\solartrack\db\schema.sql -Raw | mysql -u solar -p solar_monitor
   ```
   *(Upgrading an older MySQL `solar_monitor` database? Run `db\migration_auth_email.sql` instead.)*

3. **Verify tables:**
   ```powershell
   mysql -u solar -p -e "USE solar_monitor; SHOW TABLES;"
   ```

4. **Update `.env`:**
   ```env
   DATABASE_URL=mysql+pymysql://solar:YourStrongPassword@localhost:3306/solar_monitor
   ```

5. **Backups (MySQL):**
   The built-in UI backup button supports SQLite only. For MySQL, use `mysqldump` and back up the `uploads\` folder:
   ```powershell
   mysqldump -u solar -p solar_monitor > backup_solar_monitor.sql
   ```

---

## Historical Backfill

To load past monthly records from CSV or Excel (`.xlsx`):
- Go to **⚙️ Admin → 📥 Historical Backfill**, download the template via **📄 Download CSV Template**, and upload your `.csv` or `.xlsx` file.
- Imported records show a **CSV Import / Historical Backfill Record** badge in Review since they do not have an original scanned bill image.

---

## Gemini Model & Quota Notes

- Default model: `gemini-3.1-flash-lite` (with `GEMINI_FALLBACK_MODELS` configured in `.env`).
- Check available models for your API key from `backend\`:
  ```powershell
  python list_models.py
  ```
- Each bill extraction uses ~400 input tokens and ~150 output tokens against a 1,048,576-token model window (Free-tier limits of 15 RPM / 250K TPM / 500 RPD easily cover 5–15+ bills/month).

---

## Project Structure

```text
solartrack/
├── backend/
│   ├── app/
│   │   ├── auth.py              # JWT, bcrypt, RBAC, rate limiting, reset tokens
│   │   ├── backfill.py          # CSV / Excel historical import
│   │   ├── backup.py            # SQLite + uploads zip backups
│   │   ├── config.py            # Environment settings (.env)
│   │   ├── db.py                # SQLAlchemy engine & startup seeding
│   │   ├── mailer.py            # SMTP password-reset email delivery
│   │   ├── main.py              # FastAPI app factory & endpoints
│   │   ├── models.py            # SQLAlchemy ORM models (source of truth)
│   │   ├── schemas.py           # Pydantic schemas
│   │   ├── services.py          # Ingestion, edit audit, verify, delete, stats
│   │   ├── analytics/
│   │   │   └── calculations.py  # Exact Decimal formulas
│   │   ├── extraction/
│   │   │   ├── extractor.py     # Gemini API calls, retries, multi-page PDF
│   │   │   ├── mapping.py       # JSON -> bill columns
│   │   │   ├── validate.py      # Errors & warnings validation
│   │   │   └── extraction_schema.json
│   │   └── reports/
│   │       ├── ai_summary.py    # AI executive summary with number guardrails
│   │       └── generator.py     # ReportLab PDF generator
│   ├── build_historical_csv.py  # Utility to extract historical CSV from faculty PDF
│   ├── list_models.py           # Lists Gemini models available to your API key
│   └── requirements.txt
├── data/
│   └── historical_records_2021_2026.csv
├── db/
│   ├── schema.sql               # MySQL 8.0+ schema
│   ├── migration_auth_email.sql # Migration for existing MySQL DBs
│   └── schema_v2_patch.sql
├── docs/
│   └── FORMULAS.md
├── frontend/
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   └── vendor/chart.umd.js      # Offline Chart.js bundle
├── tests/                       # Automated pytest suite (47 tests)
├── .env.example
├── .gitignore
├── pytest.ini
└── README.md
```

---

## What Was Tested vs. Manual Checklist

**Automated tests (`47 passed` via `python -m pytest tests -v`):**
- Formula calculations (`Decimal`) against Mar-25 and Feb-25 faculty answer keys
- Mock extraction, retry/backoff, validation errors/warnings, and bill delete + re-upload
- Authentication, JWT, RBAC (`admin` vs `viewer`), login rate limiting, password policy, email/reset-link recovery, and user management
- Historical CSV import, ReportLab PDF generation, and AI summary numeric guardrails
- Golden extraction tests (`tests/test_golden.py`)

**Manual / faculty checklist:**
- Confirm with faculty: 6-monthly/yearly aggregation rule, meaning of `kvah_raw`, and college IT policy on sending bills to Gemini's Free tier vs. Pay-as-you-go billing
- Change default passwords immediately after first login, keep a strong `JWT_SECRET_KEY` in `.env`, and place behind HTTPS (nginx/Caddy) before exposing on any network
