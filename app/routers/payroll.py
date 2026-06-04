"""
Payroll router — generate and view payroll records.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.payroll import PayrollCreate, PayrollResponse, PayrollSummary

router = APIRouter()


@router.post("", response_model=PayrollResponse, status_code=201)
async def create_payroll(
    payload: PayrollCreate,
    db: AsyncSession = Depends(get_db),
):
    """Generate payroll record for an employee in a given month."""
    from app.services.payroll_service import PayrollService
    return await PayrollService(db).create(payload)


@router.get("/{payroll_id}", response_model=PayrollResponse)
async def get_payroll(payroll_id: int, db: AsyncSession = Depends(get_db)):
    """Get a single payroll record."""
    from app.services.payroll_service import PayrollService
    record = await PayrollService(db).get_by_id(payroll_id)
    if not record:
        raise HTTPException(status_code=404, detail="Payroll record not found")
    return record


@router.get("", response_model=list[PayrollSummary])
async def list_payroll(
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2000),
    department_id: int | None = None,
    db: AsyncSession = Depends(get_db),
):
    """List all payroll records for a given month/year."""
    from app.services.payroll_service import PayrollService
    return await PayrollService(db).list_by_period(month, year, department_id)
