"""Feature router — list features, access check."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from middleware.auth import get_current_user
from models.user import User
from models.feature import Feature
from schemas.feature import FeatureOut

router = APIRouter(prefix="/api/features", tags=["高阶功能"])


@router.get("", response_model=List[FeatureOut], summary="查看功能列表及解锁状态")
async def list_features(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    features = db.query(Feature).all()
    return [
        FeatureOut(
            id=f.id,
            code=f.code,
            name=f.name,
            required_points=f.required_points,
            description=f.description,
            is_unlocked=current_user.points >= f.required_points,
        )
        for f in features
    ]


@router.post("/{feature_id}/access", summary="尝试访问高阶功能")
async def access_feature(
    feature_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    feature = db.query(Feature).filter(Feature.id == feature_id).first()
    if not feature:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="功能不存在")

    if current_user.points < feature.required_points:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"积分不足，需要 {feature.required_points} 分，当前 {current_user.points} 分",
        )

    return {
        "message": f"🎉 成功访问: {feature.name}",
        "feature": feature.code,
        "your_points": current_user.points,
    }
