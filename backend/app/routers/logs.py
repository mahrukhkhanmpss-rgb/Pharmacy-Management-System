from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Optional

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user, require_role

router = APIRouter(prefix="/logs", tags=["Audit & Activity Logs"])

@router.get("", response_model=List[schemas.ActivityLogResponse])
def get_activity_logs(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["Admin"]))
):
    logs = db.query(models.ActivityLog).order_by(desc(models.ActivityLog.created_at)).limit(limit).all()
    output = []
    for log in logs:
        usr = db.query(models.User).filter(models.User.user_id == log.user_id).first() if log.user_id else None
        output.append(schemas.ActivityLogResponse(
            log_id=log.log_id,
            user_id=log.user_id,
            user_name=usr.full_name if usr else "System",
            action=log.action,
            entity=log.entity,
            entity_id=log.entity_id,
            details=log.details,
            ip_address=log.ip_address,
            created_at=log.created_at
        ))
    return output
