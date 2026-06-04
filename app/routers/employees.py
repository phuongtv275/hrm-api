"""
Employees router — CRUD endpoints.
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.employee import EmployeeCreate, EmployeeUpdate, EmployeeResponse, EmployeeListResponse

router = APIRouter()


@router.get("", response_model=EmployeeListResponse)
async def list_employees(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    department_id: Optional[int] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """List all employees with optional filters and pagination."""
    from app.services.employee_service import EmployeeService
    service = EmployeeService(db)
    return await service.list_employees(page, page_size, department_id, status)


@router.get("/{employee_id}", response_model=EmployeeResponse)
async def get_employee(
    employee_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get a single employee by ID."""
    from app.services.employee_service import EmployeeService
    service = EmployeeService(db)
    employee = await service.get_by_id(employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee


@router.post("", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
async def create_employee(
    payload: EmployeeCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new employee."""
    from app.services.employee_service import EmployeeService
    service = EmployeeService(db)
    return await service.create_employee(payload)


@router.patch("/{employee_id}", response_model=EmployeeResponse)
async def update_employee(
    employee_id: int,
    payload: EmployeeUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Partially update an employee."""
    from app.services.employee_service import EmployeeService
    service = EmployeeService(db)
    employee = await service.update_employee(employee_id, payload)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_employee(
    employee_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Soft-delete an employee (set status = inactive)."""
    from app.services.employee_service import EmployeeService
    service = EmployeeService(db)
    await service.delete_employee(employee_id)
