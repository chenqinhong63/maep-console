"""Registration and login."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user
from backend.api.middleware import client_ip
from backend.database.models import Organization, User
from backend.database.session import get_db
from backend.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from backend.schemas.user import UserOut
from backend.security.jwt import create_access_token
from backend.security.passwords import hash_password, verify_password
from backend.services.agent_seed import seed_organization_agents
from backend.services.audit import write_audit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    if db.scalar(select(Organization).where(Organization.slug == body.organization_slug)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Organization slug taken")
    if db.scalar(select(User).where(User.email == body.email)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    org = Organization(name=body.organization_name, slug=body.organization_slug, settings={})
    db.add(org)
    db.flush()

    user = User(
        organization_id=org.id,
        email=str(body.email).lower(),
        display_name=body.display_name,
        password_hash=hash_password(body.password),
        role="owner",
        is_active=True,
    )
    db.add(user)
    db.flush()

    seed_organization_agents(db, org.id)
    write_audit(
        db,
        organization_id=org.id,
        actor_user_id=user.id,
        action="create",
        resource_type="organization",
        resource_id=org.id,
        detail={"slug": org.slug},
        ip=client_ip(request),
    )
    write_audit(
        db,
        organization_id=org.id,
        actor_user_id=user.id,
        action="create",
        resource_type="user",
        resource_id=user.id,
        detail={"email": user.email, "role": user.role},
        ip=client_ip(request),
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(
        user_id=user.id,
        organization_id=user.organization_id,
        email=user.email,
        role=user.role,
    )
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == str(body.email).lower()))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive")

    write_audit(
        db,
        organization_id=user.organization_id,
        actor_user_id=user.id,
        action="login",
        resource_type="user",
        resource_id=user.id,
        ip=client_ip(request),
    )
    db.commit()

    token = create_access_token(
        user_id=user.id,
        organization_id=user.organization_id,
        email=user.email,
        role=user.role,
    )
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> User:
    return user
