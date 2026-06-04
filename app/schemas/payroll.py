"""
Pydantic schemas for Payroll endpoints.
"""
from datetime import date
from typing import Optional
from pydantic import BaseModel


class PayrollBase(BaseModel):
    employee_id: int
    period_month: int
    period_year: int
    base_salary: float
    allowance: float = 0.0
    bonus: float = 0.0
    deduction: float = 0.0
    note: Optional[str] = None


class PayrollCreate(PayrollBase):
    pass


class PayrollResponse(PayrollBase):
    id: int
    tax_amount: float
    net_salary: float
    status: str
    payment_date: Optional[date] = None

    model_config = {"from_attributes": True}


class PayrollSummary(BaseModel):
    employee_id: int
    full_name: str
    period_month: int
    period_year: int
    net_salary: float
    status: str
