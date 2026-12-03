from typing import Annotated

import jwt
import structlog
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.db.models import UserRow
from app.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)
logger = structlog.get_logger("netpulse")
SessionDep = Annotated[Session, Depends(get_session, scope="function")]


def unauthorized() -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                          detail="Authentication required or credentials are invalid",
                          headers={"WWW-Authenticate": "Bearer"})


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: SessionDep,
) -> UserRow:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized()
    try:
        claims = decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        logger.warning("authentication_failed", error_type="InvalidToken")
        raise unauthorized() from None
    user = session.scalar(select(UserRow).where(UserRow.username == claims["sub"]))
    if user is None or not user.is_active:
        logger.warning("authentication_failed", error_type="InactiveOrUnknownUser")
        raise unauthorized()
    return user


def require_admin(user: Annotated[UserRow, Depends(get_current_user)]) -> UserRow:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")
    return user
