"""Agent and agent_config read / light update APIs."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user, require_admin
from backend.api.middleware import client_ip
from backend.database.models import Agent, AgentConfig, User
from backend.database.session import get_db
from backend.schemas.agent import AgentConfigOut, AgentConfigUpdate, AgentOut, AgentUpdate
from backend.services.agent_seed import seed_organization_agents
from backend.services.audit import write_audit

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("", response_model=list[AgentOut])
def list_agents(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Agent]:
    return list(
        db.scalars(
            select(Agent)
            .where(Agent.organization_id == user.organization_id)
            .order_by(Agent.role_key)
        ).all()
    )


@router.post("/seed", response_model=list[AgentOut])
def seed_agents(
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[Agent]:
    created = seed_organization_agents(db, admin.organization_id)
    if created:
        write_audit(
            db,
            organization_id=admin.organization_id,
            actor_user_id=admin.id,
            action="seed",
            resource_type="agent",
            detail={"created": [a.role_key for a in created]},
            ip=client_ip(request),
        )
        db.commit()
    return list(
        db.scalars(
            select(Agent)
            .where(Agent.organization_id == admin.organization_id)
            .order_by(Agent.role_key)
        ).all()
    )


@router.get("/{agent_id}", response_model=AgentOut)
def get_agent(
    agent_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Agent:
    agent = db.get(Agent, agent_id)
    if agent is None or agent.organization_id != user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    return agent


@router.patch("/{agent_id}", response_model=AgentOut)
def update_agent(
    agent_id: UUID,
    body: AgentUpdate,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> Agent:
    agent = db.get(Agent, agent_id)
    if agent is None or agent.organization_id != admin.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    data = body.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(agent, key, value)
    write_audit(
        db,
        organization_id=admin.organization_id,
        actor_user_id=admin.id,
        action="update",
        resource_type="agent",
        resource_id=agent.id,
        detail=data,
        ip=client_ip(request),
    )
    db.commit()
    db.refresh(agent)
    return agent


@router.get("/{agent_id}/configs", response_model=list[AgentConfigOut])
def list_agent_configs(
    agent_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AgentConfig]:
    agent = db.get(Agent, agent_id)
    if agent is None or agent.organization_id != user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    return list(
        db.scalars(
            select(AgentConfig).where(AgentConfig.agent_id == agent_id).order_by(AgentConfig.version.desc())
        ).all()
    )


@router.patch("/{agent_id}/configs/{config_id}", response_model=AgentConfigOut)
def update_agent_config(
    agent_id: UUID,
    config_id: UUID,
    body: AgentConfigUpdate,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AgentConfig:
    agent = db.get(Agent, agent_id)
    if agent is None or agent.organization_id != admin.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    config = db.get(AgentConfig, config_id)
    if config is None or config.agent_id != agent_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Config not found")
    data = body.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(config, key, value)
    write_audit(
        db,
        organization_id=admin.organization_id,
        actor_user_id=admin.id,
        action="update",
        resource_type="agent_config",
        resource_id=config.id,
        detail=data,
        ip=client_ip(request),
    )
    db.commit()
    db.refresh(config)
    return config
