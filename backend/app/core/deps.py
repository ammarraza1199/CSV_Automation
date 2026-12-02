"""
FastAPI dependency functions for authentication and authorization.
"""
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.db.session import get_db

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
    token: str | None = None,
):
    """
    Validate Bearer token (from header or ?token= query parameter) and return the authenticated user from the database.
    Raises 401 if the token is missing, invalid, or expired.
    """
    from app.models.user import User
    from sqlalchemy import select

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    raw_token = credentials.credentials if credentials else token
    if not raw_token:
        raise credentials_exception

    try:
        payload = decode_token(raw_token)
        user_id: str | None = payload.get("sub")
        token_type: str | None = payload.get("type")
        if user_id is None or token_type != "access":
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    result = await db.execute(
        select(User).where(User.id == UUID(user_id), User.is_active == True)
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise credentials_exception

    return user


# Alias used throughout the codebase
CurrentUser = Annotated[object, Depends(get_current_user_id)]


def require_roles(*roles: str):
    """
    Dependency factory: requires that the current user has at least one of the given roles.
    Usage:  Depends(require_roles("administrator", "csv_engineer"))
    """
    async def _check(user=Depends(get_current_user_id)):
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {roles}",
            )
        return user
    return _check


def require_project_access(role_required: str | None = None):
    """
    Dependency factory: checks that the current user is a member of the
    requested project (project_id path parameter). Optionally requires a
    specific project-level role.
    """
    async def _check(
        project_id: UUID,
        user=Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db),
    ):
        from app.models.project import ProjectMembership
        from sqlalchemy import select

        # Admins bypass project membership checks
        if user.role == "administrator":
            return user

        query = select(ProjectMembership).where(
            ProjectMembership.project_id == project_id,
            ProjectMembership.user_id == user.id,
            ProjectMembership.is_active == True,
        )
        result = await db.execute(query)
        membership = result.scalar_one_or_none()

        if membership is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this project",
            )

        if role_required and membership.project_role not in (role_required, "administrator"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Project role '{role_required}' required",
            )

        return user

    return _check
