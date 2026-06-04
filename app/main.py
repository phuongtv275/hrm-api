"""
HRM API — main application entrypoint
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import auth, employees, departments, payroll

app = FastAPI(
    title="HRM API",
    description="Human Resource Management System",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(employees.router, prefix="/employees", tags=["employees"])
app.include_router(departments.router, prefix="/departments", tags=["departments"])
app.include_router(payroll.router, prefix="/payroll", tags=["payroll"])


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "hrm-api"}
