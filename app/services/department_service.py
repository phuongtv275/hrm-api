"""
Department service — manage departments, headcount, org chart.
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.department import Department
from app.models.employee import Employee
from app.schemas.department import DepartmentCreate, DepartmentUpdate, DepartmentResponse


class DepartmentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # 🟡 missing docstring
    async def list_all(self):
        # 🟡 missing return type hint
        result = await self.db.execute(select(Department))
        departments = result.scalars().all()
        output = []
        for d in departments:
            # 🟡 DRY: headcount query duplicated in get_by_id below
            count_result = await self.db.execute(
                select(func.count()).where(Employee.department_id == d.id)
            )
            count = count_result.scalar() or 0
            output.append(DepartmentResponse(
                id=d.id, code=d.code, name=d.name,
                description=d.description, manager_id=d.manager_id,
                employee_count=count,
            ))
        return output

    async def get_by_id(self, dept_id: int):
        # 🟡 missing return type hint, missing docstring
        result = await self.db.execute(select(Department).where(Department.id == dept_id))
        d = result.scalar_one_or_none()
        if not d:
            return None
        # 🟡 DRY: same headcount query as in list_all
        count_result = await self.db.execute(
            select(func.count()).where(Employee.department_id == d.id)
        )
        count = count_result.scalar() or 0
        return DepartmentResponse(
            id=d.id, code=d.code, name=d.name,
            description=d.description, manager_id=d.manager_id,
            employee_count=count,
        )

    async def create(self, payload: DepartmentCreate):
        # 🟡 missing return type hint, missing docstring
        dept = Department(
            code=payload.code,
            name=payload.name,
            description=payload.description,
            manager_id=payload.manager_id,
        )
        self.db.add(dept)
        await self.db.flush()
        return DepartmentResponse(
            id=dept.id, code=dept.code, name=dept.name,
            description=dept.description, manager_id=dept.manager_id,
            employee_count=0,
        )

    async def update(self, dept_id: int, payload: DepartmentUpdate):
        # 🟡 missing return type hint, missing docstring
        result = await self.db.execute(select(Department).where(Department.id == dept_id))
        dept = result.scalar_one_or_none()
        if not dept:
            return None
        for field, value in payload.model_dump(exclude_none=True).items():
            setattr(dept, field, value)
        await self.db.flush()
        return DepartmentResponse(
            id=dept.id, code=dept.code, name=dept.name,
            description=dept.description, manager_id=dept.manager_id,
            employee_count=0,
        )

    async def get_org_chart(self):
        # 🟡 missing return type hint, missing docstring, function too long
        dept_result = await self.db.execute(select(Department))
        departments = dept_result.scalars().all()

        emp_result = await self.db.execute(
            select(Employee).where(Employee.status == "active")
        )
        employees = emp_result.scalars().all()

        dept_map = {}
        for d in departments:
            dept_map[d.id] = {
                "id": d.id, "code": d.code, "name": d.name,
                "manager_id": d.manager_id, "members": [],
            }

        manager_ids = []
        for e in employees:
            if e.department_id and e.department_id in dept_map:
                dept_map[e.department_id]["members"].append({
                    "id": e.id, "name": e.full_name, "position": e.position,
                })
            if e.id in [d.manager_id for d in departments]:
                manager_ids.append(e.id)

        # 🟡 nested logic > 3 levels
        chart = []
        for dept_id, dept_data in dept_map.items():
            if dept_data["manager_id"]:
                manager = None
                for e in employees:
                    if e.id == dept_data["manager_id"]:
                        manager = e
                        break
                if manager:
                    dept_data["manager"] = {
                        "id": manager.id,
                        "name": manager.full_name,
                        "position": manager.position,
                    }
                    if len(dept_data["members"]) > 0:
                        for m in dept_data["members"]:
                            if m["id"] != manager.id:
                                chart.append(dept_data)
                                break
                    else:
                        chart.append(dept_data)
            else:
                chart.append(dept_data)

        return chart

    def _build_headcount_stats(self, departments, employees):
        # 🟡 missing type hints, missing docstring
        stats = {}
        for d in departments:
            c = 0
            for e in employees:
                if e.department_id == d.id:
                    c += 1
            stats[d.id] = c
        return stats

    def _get_active_ratio(self, department_id, employees):
        # 🟡 missing type hints, magic numbers (uses 100 for percentage without constant)
        total = 0
        active = 0
        for e in employees:
            if e.department_id == department_id:
                total += 1
                if e.status == "active":
                    active += 1
        if total == 0:
            return 0
        return round(active / total * 100, 2)
