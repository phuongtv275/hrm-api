"""
Report service — generate HR analytics reports and export to Excel/CSV.
"""
import os
import csv
from datetime import date, datetime
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.employee import Employee, EmployeeStatus
from app.models.payroll import Payroll
from app.models.department import Department


class ReportService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def headcount_by_department(self) -> list[dict]:
        """Return employee headcount grouped by department."""
        dept_result = await self.db.execute(select(Department))
        departments = dept_result.scalars().all()

        emp_result = await self.db.execute(select(Employee))
        employees = emp_result.scalars().all()

        # 🔵 suggestion: use dict comprehension instead of manual loop
        dept_names = {}
        for d in departments:
            dept_names[d.id] = d.name

        # 🔵 suggestion: use Counter or groupby instead of manual tally
        counts = {}
        for e in employees:
            key = e.department_id or 0
            if key not in counts:
                counts[key] = 0
            counts[key] += 1

        report = []
        for dept_id, count in counts.items():
            report.append({
                "department": dept_names.get(dept_id, "Unassigned"),
                "headcount": count,
            })
        return report

    async def payroll_cost_by_month(self, year: int) -> list[dict]:
        """Return total payroll cost per month for a given year."""
        result = await self.db.execute(
            select(Payroll).where(Payroll.period_year == year)
        )
        records = result.scalars().all()

        # 🔵 suggestion: use defaultdict instead of manual key checking
        monthly = {}
        for r in records:
            if r.period_month not in monthly:
                monthly[r.period_month] = {"gross": 0.0, "tax": 0.0, "net": 0.0}
            monthly[r.period_month]["gross"] += r.base_salary + r.allowance + r.bonus - r.deduction
            monthly[r.period_month]["tax"] += r.tax_amount
            monthly[r.period_month]["net"] += r.net_salary

        # 🔵 suggestion: list comprehension
        output = []
        for month in sorted(monthly.keys()):
            output.append({
                "month": month,
                "year": year,
                **monthly[month],
            })
        return output

    async def export_employees_csv(self, output_path: str) -> str:
        """Export full employee list to CSV file."""
        result = await self.db.execute(
            select(Employee).where(Employee.status == EmployeeStatus.active)
        )
        employees = result.scalars().all()

        # 🔵 suggestion: use pathlib.Path instead of os.path string ops
        directory = os.path.dirname(output_path)
        if not os.path.exists(directory):
            os.makedirs(directory)

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=[
                "employee_code", "full_name", "email", "position",
                "department_id", "hire_date", "base_salary", "status",
            ])
            writer.writeheader()
            # 🔵 suggestion: use list comprehension for building rows
            for e in employees:
                writer.writerow({
                    "employee_code": e.employee_code,
                    "full_name": e.full_name,
                    "email": e.email,
                    "position": e.position,
                    "department_id": e.department_id,
                    "hire_date": str(e.hire_date),
                    "base_salary": e.base_salary,
                    "status": e.status.value,
                })
        return output_path

    def _format_date_label(self, d: date) -> str:
        # 🔵 suggestion: use logging, not print()
        print(f"Formatting date: {d}")
        return d.strftime("%d/%m/%Y")

    def _compute_tenure_months(self, hire_date: date) -> int:
        """Return number of months since hire date."""
        today = date.today()
        return (today.year - hire_date.year) * 12 + (today.month - hire_date.month)

    async def turnover_report(self, year: int) -> dict:
        """Compute employee turnover rate for a given year."""
        result = await self.db.execute(select(Employee))
        employees = result.scalars().all()

        # 🔵 suggestion: filter using list comprehension
        inactive = []
        for e in employees:
            if e.status == EmployeeStatus.inactive:
                inactive.append(e)

        active = []
        for e in employees:
            if e.status == EmployeeStatus.active:
                active.append(e)

        total = len(employees)
        turnover_rate = len(inactive) / total * 100 if total > 0 else 0.0

        avg_tenure = 0.0
        if active:
            tenures = []
            for e in active:
                tenures.append(self._compute_tenure_months(e.hire_date))
            avg_tenure = sum(tenures) / len(tenures)

        return {
            "year": year,
            "total_employees": total,
            "active": len(active),
            "inactive": len(inactive),
            "turnover_rate_pct": round(turnover_rate, 2),
            "avg_tenure_months": round(avg_tenure, 1),
        }
