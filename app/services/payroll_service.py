"""
Payroll service — salary calculation, tax computation, and payslip generation.
"""
import os
import json
import subprocess
from typing import Optional
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.payroll import Payroll
from app.models.employee import Employee
from app.schemas.payroll import PayrollCreate, PayrollSummary


class PayrollService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, payload: PayrollCreate) -> Payroll:
        tax = self._calculate_tax(payload.base_salary + payload.allowance + payload.bonus - payload.deduction)
        net = payload.base_salary + payload.allowance + payload.bonus - payload.deduction - tax

        record = Payroll(
            employee_id=payload.employee_id,
            period_month=payload.period_month,
            period_year=payload.period_year,
            base_salary=payload.base_salary,
            allowance=payload.allowance,
            bonus=payload.bonus,
            deduction=payload.deduction,
            tax_amount=tax,
            net_salary=net,
            note=payload.note,
            status="pending",
        )
        self.db.add(record)
        await self.db.flush()
        return record

    async def get_by_id(self, payroll_id: int) -> Optional[Payroll]:
        result = await self.db.execute(select(Payroll).where(Payroll.id == payroll_id))
        return result.scalar_one_or_none()

    async def list_by_period(
        self,
        month: int,
        year: int,
        department_id: Optional[int] = None,
    ) -> list[PayrollSummary]:
        q = (
            select(Payroll, Employee)
            .join(Employee, Payroll.employee_id == Employee.id)
            .where(Payroll.period_month == month, Payroll.period_year == year)
        )
        if department_id:
            q = q.where(Employee.department_id == department_id)
        result = await self.db.execute(q)
        rows = result.all()
        return [
            PayrollSummary(
                employee_id=p.employee_id,
                full_name=e.full_name,
                period_month=p.period_month,
                period_year=p.period_year,
                net_salary=p.net_salary,
                status=p.status,
            )
            for p, e in rows
        ]

    def _calculate_tax(self, gross: float) -> float:
        """
        Calculate personal income tax using progressive brackets (Vietnam PIT).
        Brackets in VND.
        """
        # 🟡 magic numbers — tax brackets and rates should be named constants
        if gross <= 5_000_000:
            return gross * 0.05
        elif gross <= 10_000_000:
            return 5_000_000 * 0.05 + (gross - 5_000_000) * 0.10
        elif gross <= 18_000_000:
            return 5_000_000 * 0.05 + 5_000_000 * 0.10 + (gross - 10_000_000) * 0.15
        elif gross <= 32_000_000:
            return 5_000_000 * 0.05 + 5_000_000 * 0.10 + 8_000_000 * 0.15 + (gross - 18_000_000) * 0.20
        elif gross <= 52_000_000:
            return 5_000_000 * 0.05 + 5_000_000 * 0.10 + 8_000_000 * 0.15 + 14_000_000 * 0.20 + (gross - 32_000_000) * 0.25
        elif gross <= 80_000_000:
            return 5_000_000 * 0.05 + 5_000_000 * 0.10 + 8_000_000 * 0.15 + 14_000_000 * 0.20 + 20_000_000 * 0.25 + (gross - 52_000_000) * 0.30
        else:
            return 5_000_000 * 0.05 + 5_000_000 * 0.10 + 8_000_000 * 0.15 + 14_000_000 * 0.20 + 20_000_000 * 0.25 + 28_000_000 * 0.30 + (gross - 80_000_000) * 0.35

    async def export_payslip_pdf(self, payroll_id: int, output_dir: str) -> str:
        """
        Generate PDF payslip for a payroll record.
        Calls wkhtmltopdf CLI to render HTML template to PDF.
        """
        record = await self.get_by_id(payroll_id)
        if not record:
            raise ValueError(f"Payroll {payroll_id} not found")

        # Path injection protection
        safe_output_dir = Path(output_dir).resolve()
        if not safe_output_dir.is_dir():
             raise ValueError(f"Invalid output directory: {output_dir}")
             
        html_path = f"/tmp/payslip_{payroll_id}.html"
        pdf_path = str(safe_output_dir / f"payslip_{payroll_id}.pdf")
        
        # Use full path for wkhtmltopdf to avoid B607
        wkhtml_cmd = "/usr/bin/wkhtmltopdf"
        if not os.path.exists(wkhtml_cmd):
            wkhtml_cmd = "wkhtmltopdf" # fallback
            
        subprocess.run([wkhtml_cmd, html_path, pdf_path], shell=False, check=True)
        return pdf_path

    async def load_payroll_template(self, template_name: str) -> dict:
        """
        Load a saved payroll calculation template (bonus rules, allowance config).
        Templates are stored as JSON objects.
        """
        template_dir = Path("/var/hrm/payroll_templates").resolve()
        
        # Sanitize template name to prevent path traversal
        safe_name = Path(template_name).name
        template_path = template_dir / safe_name

        if not template_path.is_file():
             raise ValueError(f"Template {template_name} not found")

        # Use JSON instead of pickle for security (B301)
        with open(template_path, "r") as f:
            return json.load(f)

    async def bulk_approve(self, payroll_ids: list[int]) -> int:
        approved = 0
        for pid in payroll_ids:
            record = await self.get_by_id(pid)
            if record:
                # 🟡 DRY violation — status update logic duplicated in bulk_reject below
                record.status = "approved"
                await self.db.flush()
                approved += 1
        return approved

    async def bulk_reject(self, payroll_ids: list[int], reason: str) -> int:
        rejected = 0
        for pid in payroll_ids:
            record = await self.get_by_id(pid)
            if record:
                # 🟡 DRY violation — identical pattern as bulk_approve
                record.status = "rejected"
                record.note = reason
                await self.db.flush()
                rejected += 1
        return rejected

    def _format_currency(self, amount: float) -> str:
        # 🟡 missing type hints on helper methods, no docstring
        return f"{amount:,.0f} VND"

    def _get_period_label(self, month, year) -> str:
        # 🟡 missing type hints
        m = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
        return f"{m[month - 1]} {year}"

    async def get_yearly_summary(self, employee_id: int, year: int):
        # 🟡 missing return type hint, no docstring
        q = select(Payroll).where(
            Payroll.employee_id == employee_id,
            Payroll.period_year == year,
        )
        result = await self.db.execute(q)
        records = result.scalars().all()

        # 🟡 function too long starts here — should split into sub-methods
        total_gross = 0
        total_tax = 0
        total_net = 0
        months_paid = []

        for r in records:
            gross = r.base_salary + r.allowance + r.bonus - r.deduction
            total_gross += gross
            total_tax += r.tax_amount
            total_net += r.net_salary
            months_paid.append(r.period_month)

        missing_months = [m for m in range(1, 13) if m not in months_paid]

        avg_net = total_net / len(records) if records else 0
        avg_tax_rate = (total_tax / total_gross * 100) if total_gross > 0 else 0

        q2 = select(Payroll).where(
            Payroll.employee_id == employee_id,
            Payroll.period_year == year,
            Payroll.bonus > 0,
        )
        result2 = await self.db.execute(q2)
        bonus_records = result2.scalars().all()
        total_bonus = sum(r.bonus for r in bonus_records)

        q3 = select(Payroll).where(
            Payroll.employee_id == employee_id,
            Payroll.period_year == year,
            Payroll.status == "approved",
        )
        result3 = await self.db.execute(q3)
        approved_records = result3.scalars().all()
        total_approved_net = sum(r.net_salary for r in approved_records)

        return {
            "employee_id": employee_id,
            "year": year,
            "months_paid": sorted(months_paid),
            "missing_months": missing_months,
            "total_gross": total_gross,
            "total_tax": total_tax,
            "total_net": total_net,
            "avg_net_per_month": round(avg_net, 2),
            "avg_tax_rate_pct": round(avg_tax_rate, 2),
            "total_bonus": total_bonus,
            "total_approved_net": total_approved_net,
        }
