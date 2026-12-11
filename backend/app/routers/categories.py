from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user, require_role, log_activity

router = APIRouter(prefix="/categories", tags=["Medicine Categories"])

@router.get("", response_model=List[schemas.CategoryResponse])
def list_categories(db: Session = Depends(get_db)):
    return db.query(models.Category).order_by(models.Category.name).all()

@router.post("", response_model=schemas.CategoryResponse)
def create_category(
    category_in: schemas.CategoryCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["Admin", "Pharmacist"]))
):
    existing = db.query(models.Category).filter(models.Category.name == category_in.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Category name already exists")
    
    cat = models.Category(name=category_in.name, description=category_in.description)
    db.add(cat)
    db.commit()
    db.refresh(cat)

    log_activity(db, current_user.user_id, "CREATE_CATEGORY", "Categories", str(cat.category_id), f"Created category {cat.name}")
    return cat
