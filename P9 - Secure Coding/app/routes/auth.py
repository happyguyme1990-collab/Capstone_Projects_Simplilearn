from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import SessionDep, get_current_user, unauthorized
from app.db.models import UserRow
from app.schemas import LoginRequest, TokenResponse, UserResponse
from app.security import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/login", response_model=TokenResponse)
def login(credentials: LoginRequest, session: SessionDep) -> TokenResponse:
    user = session.scalar(select(UserRow).where(UserRow.username == credentials.username))
    if user is None or not user.is_active or not verify_password(
        credentials.password, user.hashed_password if user else None
    ):
        raise unauthorized()
    from app.config import JWT_ACCESS_TOKEN_EXPIRE_MINUTES

    return TokenResponse(
        access_token=create_access_token(user.username),
        expires_in=JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.get("/me", response_model=UserResponse)
def me(user: Annotated[UserRow, Depends(get_current_user)]) -> UserRow:
    return user
