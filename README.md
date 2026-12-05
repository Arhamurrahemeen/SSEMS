# SSEMS

Student Society and Event Management System: a FastAPI backend, a React/Vite frontend, and a MySQL database.

## Requirements

- Python 3.13
- Node.js 20 or newer with npm
- MySQL 8.0 or newer

## Quick start on Windows

### 1. Create a database

The schema dump creates the `ssems_db` database and drops/recreates its tables. **Only import it into a new, empty demo database**; do not use it to update a database containing data you need to keep.

From the repository root, import the schema with the MySQL command-line client:

```powershell
$env:MYSQL_PWD = "your-mysql-root-password"
cmd /c "mysql --user=root < ssems_schema.sql"
Remove-Item Env:MYSQL_PWD
```

### 2. Configure the application

Copy the example environment file and edit `.env` with your local MySQL credentials. Set `JWT_SECRET_KEY` to a long, random value and `DEMO_PASSWORD` to a strong password for the generated demo accounts.

```powershell
Copy-Item .env.example .env
```

The default database settings target `127.0.0.1:3306` and the `ssems_db` database. `.env` is ignored by Git; do not commit it or share its secrets.

### 3. Install dependencies

Run these commands from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Set-Location frontend
npm ci
Set-Location ..
```

### 4. Prepare demo data

With MySQL running and `.env` configured, seed the database:

```powershell
.\.venv\Scripts\python.exe -m scripts.seed_database
```

The demo accounts use the `DEMO_PASSWORD` value from `.env`. For example, the administrator account is `admin.demo@ssems.edu.pk`; a sample student account is `student001@ssems.edu.pk`.

### 5. Run the app

Open two PowerShell terminals in the repository root.

Backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
Set-Location frontend
npm run dev -- --host 127.0.0.1
```

Open <http://127.0.0.1:5173/>. The API is at <http://127.0.0.1:8000/> and its interactive documentation is at <http://127.0.0.1:8000/docs>. The health check at <http://127.0.0.1:8000/health> does not require a database connection; login and other data-backed features do.

## Tests and frontend checks

The backend tests use the configured MySQL database and need the schema and core seed data. Run them from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The tests create test records and roll them back; use a local development database, not production data.

Run frontend checks from `frontend`:

```powershell
npm run lint
npm run build
```

## Configuration reference

See [.env.example](.env.example) for all settings. `JWT_SECRET_KEY` and `DB_PASSWORD` are required. `DEMO_PASSWORD` is required when running the demo seeder. `VITE_API_BASE_URL` can optionally override the frontend API URL; by default it uses `http://127.0.0.1:8000/api/v1`.
