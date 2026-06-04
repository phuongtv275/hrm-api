# HRM API — Human Resource Management System

FastAPI-based REST API for managing company employees, departments, payroll, and reports.

## Tech Stack
- **FastAPI** 0.110+
- **SQLAlchemy** 2.0 (async)
- **PostgreSQL**
- **Pydantic** v2
- **Alembic** migrations
- **JWT** authentication

## Project Structure

```
hrm-api/
├── app/
│   ├── main.py              # App entrypoint
│   ├── core/
│   │   ├── config.py        # Settings
│   │   ├── database.py      # DB session
│   │   └── security.py      # JWT / password hashing
│   ├── models/
│   │   ├── employee.py      # Employee ORM model
│   │   ├── department.py    # Department ORM model
│   │   └── payroll.py       # Payroll ORM model
│   ├── schemas/
│   │   ├── employee.py      # Pydantic schemas
│   │   ├── department.py
│   │   └── payroll.py
│   ├── routers/
│   │   ├── auth.py          # /auth endpoints
│   │   ├── employees.py     # /employees endpoints
│   │   ├── departments.py   # /departments endpoints
│   │   └── payroll.py       # /payroll endpoints
│   └── services/
│       ├── employee_service.py
│       ├── payroll_service.py
│       └── report_service.py
├── tests/
├── requirements.txt
└── alembic.ini
```

## Setup

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## API Docs

Available at `http://localhost:8000/docs`
