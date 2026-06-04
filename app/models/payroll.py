"""
Payroll ORM model.
"""
from datetime import date
from typing import Optional

from sqlalchemy import ForeignKey, Date, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Payroll(Base):
    __tablename__ = "payrolls"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"))
    period_month: Mapped[int] = mapped_column()   # 1-12
    period_year: Mapped[int] = mapped_column()
    base_salary: Mapped[float] = mapped_column(Numeric(15, 2))
    allowance: Mapped[float] = mapped_column(Numeric(15, 2), default=0)
    bonus: Mapped[float] = mapped_column(Numeric(15, 2), default=0)
    deduction: Mapped[float] = mapped_column(Numeric(15, 2), default=0)
    tax_amount: Mapped[float] = mapped_column(Numeric(15, 2), default=0)
    net_salary: Mapped[float] = mapped_column(Numeric(15, 2))
    payment_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")

    employee: Mapped["Employee"] = relationship(back_populates="payrolls")
