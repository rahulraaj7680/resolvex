"""Campus reference metadata endpoints: departments, locations, categories, and staff."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.domain import Category, Department, Location, User, UserRole
from app.schemas.schemas import CategoryRead, DepartmentRead, LocationRead, UserSummary

router = APIRouter(prefix="/meta", tags=["Metadata"])


@router.get("/departments", response_model=list[DepartmentRead])
def list_departments(db: Session = Depends(get_db)):
    return list(db.scalars(select(Department).order_by(Department.name)))


@router.get("/locations", response_model=list[LocationRead])
def list_locations(db: Session = Depends(get_db)):
    return list(db.scalars(select(Location).order_by(Location.building, Location.room)))


@router.get("/categories", response_model=list[CategoryRead])
def list_categories(db: Session = Depends(get_db)):
    return list(db.scalars(select(Category).order_by(Category.name)))


@router.get("/staff", response_model=list[UserSummary])
def list_maintenance_staff(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return list(
        db.scalars(
            select(User)
            .where(User.role == UserRole.STAFF, User.is_active.is_(True))
            .order_by(User.full_name)
        )
    )
