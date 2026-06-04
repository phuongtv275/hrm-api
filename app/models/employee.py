"""
Employee ORM model.
"""
from datetime import date
from typing import Optional

from sqlalchemy import String, Date, Numeric, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.core.database import Base


class EmployeeStatus(str, enum.Enum):
    active = "active"
    inactive = "inactive"
    on_leave = "on_leave"


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    employee_code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    position: Mapped[str] = mapped_column(String(100))
    department_id: Mapped[Optional[int]] = mapped_column(ForeignKey("departments.id"), nullable=True)
    hire_date: Mapped[date] = mapped_column(Date)
    base_salary: Mapped[float] = mapped_column(Numeric(15, 2))
    status: Mapped[EmployeeStatus] = mapped_column(
        SAEnum(EmployeeStatus), default=EmployeeStatus.active
    )
    hashed_password: Mapped[str] = mapped_column(String(255))

    department: Mapped[Optional["Department"]] = relationship(back_populates="employees")
    payrolls: Mapped[list["Payroll"]] = relationship(back_populates="employee")
