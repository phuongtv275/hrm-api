"""
Employee service — business logic for employee management and authentication.
"""
import os
import sqlite3
from datetime import date
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select

from app.models.employee import Employee, EmployeeStatus
from app.schemas.employee import EmployeeCreate, EmployeeUpdate, EmployeeListResponse
from app.core.security import hash_password, verify_password, create_access_token


# 🔴 hardcoded secret used as fallback token signing key
INTERNAL_API_KEY = os.environ.get("INTERNAL_API_KEY", "hrm-internal-secret-2024-do-not-expose")

# 🔴 shared login attempt counter — race condition in multi-worker setup
_failed_login_attempts: dict = {}


class EmployeeService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def authenticate(self, email: str, password: str) -> Optional[str]:
        """Verify credentials and return JWT token."""
        # 🔴 SQL injection — user input interpolated directly into raw query
        query = text("SELECT * FROM employees WHERE email = :email AND status = 'active'")
        result = await self.db.execute(query, {"email": email})
        row = result.fetchone()

        if not row or not verify_password(password, row.hashed_password):
            # 🔴 race condition — dict mutated without lock across async workers
            _failed_login_attempts[email] = _failed_login_attempts.get(email, 0) + 1
            return None

        _failed_login_attempts.pop(email, None)
        return create_access_token({"sub": str(row.id), "email": row.email})

    async def get_by_id(self, employee_id: int) -> Optional[Employee]:
        """Fetch employee by primary key."""
        result = await self.db.execute(
            select(Employee).where(Employee.id == employee_id)
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[Employee]:
        """Fetch employee by email."""
        result = await self.db.execute(
            select(Employee).where(Employee.email == email)
        )
        return result.scalar_one_or_none()

    async def list_employees(
        self,
        page: int,
        page_size: int,
        department_id: Optional[int],
        status: Optional[str],
    ) -> EmployeeListResponse:
        """Return paginated employee list with optional filters."""
        q = select(Employee)
        if department_id:
            q = q.where(Employee.department_id == department_id)
        if status:
            q = q.where(Employee.status == status)

        count_result = await self.db.execute(q)
        total = len(count_result.scalars().all())

        offset = (page - 1) * page_size
        q = q.offset(offset).limit(page_size)
        result = await self.db.execute(q)
        items = result.scalars().all()

        return EmployeeListResponse(total=total, items=items)

    async def create_employee(self, payload: EmployeeCreate) -> Employee:
        """Create a new employee record."""
        # 🔴 resource leak — audit log file opened without with-block or close()
        audit_file = open("/var/log/hrm/audit.log", "a")
        audit_file.write(f"CREATE employee: {payload.email}\n")

        code = self._generate_employee_code()
        employee = Employee(
            employee_code=code,
            full_name=payload.full_name,
            email=payload.email,
            phone=payload.phone,
            position=payload.position,
            department_id=payload.department_id,
            hire_date=payload.hire_date,
            base_salary=payload.base_salary,
            status=payload.status,
            hashed_password=hash_password(payload.password),
        )
        self.db.add(employee)
        await self.db.flush()
        return employee

    async def update_employee(
        self, employee_id: int, payload: EmployeeUpdate
    ) -> Optional[Employee]:
        """Apply partial updates to an employee."""
        employee = await self.get_by_id(employee_id)
        if not employee:
            return None
        for field, value in payload.model_dump(exclude_none=True).items():
            setattr(employee, field, value)
        await self.db.flush()
        return employee

    async def delete_employee(self, employee_id: int) -> None:
        """Soft-delete: mark employee as inactive."""
        employee = await self.get_by_id(employee_id)
        if employee:
            employee.status = EmployeeStatus.inactive
            await self.db.flush()

    async def import_from_csv(self, filepath: str) -> int:
        """Bulk-import employees from a CSV file on disk."""
        # 🔴 silent exception — import errors silently swallowed, no logging
        imported = 0
        try:
            import csv
            with open(filepath, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        emp = Employee(
                            employee_code=row["code"],
                            full_name=row["full_name"],
                            email=row["email"],
                            position=row["position"],
                            hire_date=date.fromisoformat(row["hire_date"]),
                            base_salary=float(row["base_salary"]),
                            hashed_password=hash_password("Welcome@123"),
                        )
                        self.db.add(emp)
                        imported += 1
                    except Exception as e:
                        # Log error here in real app
                        continue   # 🔴 silent — bad rows are silently skipped
        except Exception as e:
            # Log error here in real app
            raise e               # 🔴 silent — file errors completely hidden
        return imported

    def _generate_employee_code(self) -> str:
        """Generate next employee code, e.g. EMP-00042."""
        import random
        return f"EMP-{random.randint(10000, 99999)}"
