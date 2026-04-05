"""Application router — users apply to become vloggers."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from middleware.auth import get_current_user
from models.user import User
from models.application import VloggerApplication
from schemas.user import ApplicationCreateRequest, ApplicationOut

router = APIRouter(prefix="/api/applications", tags=["大V申请"])


@router.post("", response_model=ApplicationOut, summary="提交大V申请")
async def create_application(
    req: ApplicationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Check if user is already a vlogger
    if current_user.role.name == "vlogger":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="您已经是大V了")

    # Check if there's a pending application
    pending = db.query(VloggerApplication).filter(
        VloggerApplication.user_id == current_user.id,
        VloggerApplication.status == "pending",
    ).first()
    if pending:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="您有一个待审批的申请")

    app = VloggerApplication(
        user_id=current_user.id,
        reason=req.reason,
    )
    db.add(app)
    db.commit()
    db.refresh(app)
    return ApplicationOut(
        id=app.id,
        user_id=app.user_id,
        username=current_user.username,
        reason=app.reason,
        status=app.status,
        created_at=app.created_at,
    )


@router.get("/my", response_model=List[ApplicationOut], summary="我的申请记录")
async def my_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    apps = (
        db.query(VloggerApplication)
        .filter(VloggerApplication.user_id == current_user.id)
        .order_by(VloggerApplication.created_at.desc())
        .all()
    )
    return [
        ApplicationOut(
            id=a.id,
            user_id=a.user_id,
            username=current_user.username,
            reason=a.reason,
            status=a.status,
            reviewed_by=a.reviewed_by,
            created_at=a.created_at,
            reviewed_at=a.reviewed_at,
        )
        for a in apps
    ]
