"""
Departments router — CRUD endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.department import DepartmentCreate, DepartmentUpdate, DepartmentResponse

router = APIRouter()


@router.get("", response_model=list[DepartmentResponse])
async def list_departments(db: AsyncSession = Depends(get_db)):
    """List all departments."""
    from app.services.department_service import DepartmentService
    return await DepartmentService(db).list_all()


@router.get("/{dept_id}", response_model=DepartmentResponse)
async def get_department(dept_id: int, db: AsyncSession = Depends(get_db)):
    """Get a department by ID."""
    from app.services.department_service import DepartmentService
    dept = await DepartmentService(db).get_by_id(dept_id)
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    return dept


@router.post("", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
async def create_department(
    payload: DepartmentCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new department."""
    from app.services.department_service import DepartmentService
    return await DepartmentService(db).create(payload)


@router.patch("/{dept_id}", response_model=DepartmentResponse)
async def update_department(
    dept_id: int,
    payload: DepartmentUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update department info."""
    from app.services.department_service import DepartmentService
    dept = await DepartmentService(db).update(dept_id, payload)
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    return dept
