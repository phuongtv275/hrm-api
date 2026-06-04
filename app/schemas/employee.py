"""
Pydantic schemas for Employee endpoints.
"""
from datetime import date
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator

from app.models.employee import EmployeeStatus


class EmployeeBase(BaseModel):
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    position: str
    department_id: Optional[int] = None
    hire_date: date
    base_salary: float
    status: EmployeeStatus = EmployeeStatus.active


class EmployeeCreate(EmployeeBase):
    password: str

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    position: Optional[str] = None
    department_id: Optional[int] = None
    base_salary: Optional[float] = None
    status: Optional[EmployeeStatus] = None


class EmployeeResponse(EmployeeBase):
    id: int
    employee_code: str

    model_config = {"from_attributes": True}


class EmployeeListResponse(BaseModel):
    total: int
    items: list[EmployeeResponse]
