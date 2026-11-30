"""User CRUD within the caller's organization."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user, require_admin
from backend.api.middleware import client_ip
from backend.database.models import User
from backend.database.session import get_db
from backend.schemas.user import UserCreate, UserOut, UserUpdate
from backend.security.passwords import hash_password
from backend.services.audit import write_audit

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def list_users(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[User]:
    return list(
        db.scalars(select(User).where(User.organization_id == user.organization_id).order_by(User.created_at)).all()
    )


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    body: UserCreate,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> User:
    email = str(body.email).lower()
    exists = db.scalar(
        select(User).where(User.organization_id == admin.organization_id, User.email == email)
    )
    if exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already in organization")
    new_user = User(
        organization_id=admin.organization_id,
        email=email,
        display_name=body.display_name,
        password_hash=hash_password(body.password),
        role=body.role,
        is_active=True,
    )
    db.add(new_user)
    db.flush()
    write_audit(
        db,
        organization_id=admin.organization_id,
        actor_user_id=admin.id,
        action="create",
        resource_type="user",
        resource_id=new_user.id,
        detail={"email": new_user.email, "role": new_user.role},
        ip=client_ip(request),
    )
    db.commit()
    db.refresh(new_user)
    return new_user


@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    target = db.get(User, user_id)
    if target is None or target.organization_id != user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return target


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: UUID,
    body: UserUpdate,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> User:
    target = db.get(User, user_id)
    if target is None or target.organization_id != admin.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    data = body.model_dump(exclude_unset=True)
    password = data.pop("password", None)
    for key, value in data.items():
        setattr(target, key, value)
    if password is not None:
        target.password_hash = hash_password(password)
    write_audit(
        db,
        organization_id=admin.organization_id,
        actor_user_id=admin.id,
        action="update",
        resource_type="user",
        resource_id=target.id,
        detail={k: v for k, v in data.items()},
        ip=client_ip(request),
    )
    db.commit()
    db.refresh(target)
    return target


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: UUID,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> None:
    target = db.get(User, user_id)
    if target is None or target.organization_id != admin.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if target.id == admin.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete yourself")
    write_audit(
        db,
        organization_id=admin.organization_id,
        actor_user_id=admin.id,
        action="delete",
        resource_type="user",
        resource_id=target.id,
        detail={"email": target.email},
        ip=client_ip(request),
    )
    db.delete(target)
    db.commit()
