"""
Service for automatic department routing based on location and category.
"""

from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.complaint import ComplaintCategory
from app.models.department import Department


# Category to department code mapping
CATEGORY_DEPARTMENT_MAP = {
    ComplaintCategory.GARBAGE: "SANITATION",
    ComplaintCategory.OVERFLOWING_DUSTBIN: "SANITATION",
    ComplaintCategory.ILLEGAL_DUMPING: "SANITATION",
    ComplaintCategory.BROKEN_ROAD: "ROADS",
    ComplaintCategory.POTHOLE: "ROADS",
    ComplaintCategory.WATER_LEAKAGE: "WATER",
    ComplaintCategory.SEWAGE_PROBLEM: "SEWAGE",
    ComplaintCategory.STREET_LIGHT: "ELECTRICITY",
    ComplaintCategory.OPEN_MANHOLE: "SEWAGE",
    ComplaintCategory.FALLEN_TREE: "PARKS",
    ComplaintCategory.DEAD_ANIMAL: "SANITATION",
    ComplaintCategory.PUBLIC_TOILET: "SANITATION",
    ComplaintCategory.CONSTRUCTION_WASTE: "SANITATION",
    ComplaintCategory.E_WASTE: "WASTE_MGMT",
    ComplaintCategory.HAZARDOUS_WASTE: "HAZMAT",
    ComplaintCategory.OTHER: "GENERAL",
}


class DepartmentRouter:
    """
    Routes complaints to appropriate government departments.
    Uses location and category to determine routing.
    """
    
    @classmethod
    async def get_department_for_complaint(
        cls,
        db: AsyncSession,
        category: ComplaintCategory,
        city: str,
        state: str,
        ward: Optional[str] = None
    ) -> Optional[Department]:
        """
        Find the appropriate department for a complaint.
        Considers category, city, and ward coverage.
        """
        dept_code = CATEGORY_DEPARTMENT_MAP.get(category, "GENERAL")
        
        # Try to find department with ward-level match first
        if ward:
            query = select(Department).where(
                Department.code.like(f"%{dept_code}%"),
                Department.city == city,
                Department.state == state,
                Department.is_active == True,
                Department.wards_covered.contains([ward])
            )
            result = await db.execute(query)
            department = result.scalar_one_or_none()
            if department:
                return department
        
        # Fall back to city-level department
        query = select(Department).where(
            Department.code.like(f"%{dept_code}%"),
            Department.city == city,
            Department.state == state,
            Department.is_active == True
        )
        result = await db.execute(query)
        department = result.scalar_one_or_none()
        
        if department:
            return department
        
        # Fall back to state-level department
        query = select(Department).where(
            Department.code.like(f"%{dept_code}%"),
            Department.state == state,
            Department.is_active == True
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    @classmethod
    async def get_category_for_department(
        cls,
        department_code: str
    ) -> list[ComplaintCategory]:
        """Get all categories handled by a department."""
        return [
            cat for cat, code in CATEGORY_DEPARTMENT_MAP.items()
            if code in department_code
        ]
