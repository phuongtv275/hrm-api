"""
Pydantic schemas for Department endpoints.
"""
from typing import Optional
from pydantic import BaseModel


class DepartmentBase(BaseModel):
    code: str
    name: str
    description: Optional[str] = None
    manager_id: Optional[int] = None


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    manager_id: Optional[int] = None


class DepartmentResponse(DepartmentBase):
    id: int
    employee_count: int = 0

    model_config = {"from_attributes": True}
