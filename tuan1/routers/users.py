
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, selectinload

from models.user_model import User
from schemas.user_schema import UserResponse
from database import get_db

from dependencies.auth_dependency import (
    get_current_user,
    require_permission
)

router = APIRouter(
    prefix="/users",
    tags=["Users"]
)


@router.get(
    "/me",
    response_model=UserResponse
)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user


@router.get(
    "/all",
    response_model=list[UserResponse]
)
def get_all_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("user:read"))
):
    users = db.query(User).options(selectinload(User.roles)).all()
    return users
