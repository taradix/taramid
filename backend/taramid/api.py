"""API service."""

import logging
import uuid
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from taramid.auth import get_current_user_id, get_current_user_roles
from taramid.db import db_transaction
from taramid.deps import DbDep, KeycloakAdminDep
from taramid.invitation import (
    InvitationAlreadyExistsError,
    InvitationCreate,
    InvitationDetails,
    InvitationExpiredError,
    InvitationManager,
    InvitationNotFoundError,
    InvitationValidationError,
)


class InvitationAccept(BaseModel):

    password: str = Field(..., min_length=8)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Tara Authentication Service",
    description="Backend service for managing user invitations and authentication",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def require_admin(roles: Annotated[list[str], Depends(get_current_user_roles)]) -> None:
    if "admin" not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required",
        )


def get_invitation_manager(db: DbDep, keycloak_admin: KeycloakAdminDep) -> InvitationManager:
    return InvitationManager(db=db, keycloak_admin=keycloak_admin)

InvitationManagerDep = Annotated[InvitationManager, Depends(get_invitation_manager)]


@app.get("/")
def root():
    return {
        "service": "Tara Authentication Service",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/api/invitations", dependencies=[Depends(get_current_user_id)])
def get_invitations(manager: InvitationManagerDep) -> list[InvitationDetails]:
    return [InvitationDetails.model_validate(i) for i in manager.get_invitations()]


@app.post("/api/invitations", dependencies=[Depends(require_admin)])
def post_invitation(
    create: InvitationCreate,
    manager: InvitationManagerDep,
    creator_id: Annotated[str, Depends(get_current_user_id)],
) -> InvitationDetails:
    with db_transaction(manager.db):
        invitation = manager.create_invitation(create, uuid.UUID(creator_id))

    return InvitationDetails.model_validate(invitation)


@app.post("/api/invitations/{invitation_id}/resend", dependencies=[Depends(require_admin)])
def resend_invitation(invitation_id: uuid.UUID, manager: InvitationManagerDep) -> InvitationDetails:
    with db_transaction(manager.db):
        invitation = manager.resend_invitation(invitation_id)

    return InvitationDetails.model_validate(invitation)


@app.delete("/api/invitations/{invitation_id}", dependencies=[Depends(require_admin)])
def delete_invitation(invitation_id: uuid.UUID, manager: InvitationManagerDep) -> InvitationDetails:
    with db_transaction(manager.db):
        invitation = manager.revoke_invitation(invitation_id)

    return InvitationDetails.model_validate(invitation)


@app.post("/api/invitations/{invitation_id}/accept")
def accept_invitation(
    invitation_id: uuid.UUID,
    accept: InvitationAccept,
    manager: InvitationManagerDep,
) -> InvitationDetails:
    with db_transaction(manager.db):
        invitation = manager.accept_invitation(invitation_id, accept.password)

    return InvitationDetails.model_validate(invitation)


error_handlers = {
    InvitationAlreadyExistsError: 409,
    InvitationNotFoundError: 404,
    InvitationValidationError: 400,
    InvitationExpiredError: 410,
}


def create_error_handler(exc_class, status_code):
    async def error_handler(request: Request, exc: Exception):
        logger.warning(f"{exc_class.__name__} at {request.url}: {exc}")
        return JSONResponse(
            status_code=status_code,
            content={"error": exc_class.__name__, "detail": str(exc)},
        )
    return error_handler


for exc_type, status_code in error_handlers.items():
    app.exception_handler(exc_type)(create_error_handler(exc_type, status_code))
