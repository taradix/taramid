"""API service."""

import logging
import os
import uuid
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from taramid.auth import CurrentUser, get_current_user
from taramid.db import db_transaction
from taramid.deps import DbDep, KeycloakAdminDep
from taramid.invitation import (
    InvitationAlreadyExistsError,
    InvitationCreate,
    InvitationDetails,
    InvitationManager,
    InvitationNotFoundError,
    InvitationValidationError,
    get_grantable_groups,
)
from taramid.models import InvitationModel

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

UserDep = Annotated[CurrentUser, Depends(get_current_user)]


def get_invitation_manager(db: DbDep, keycloak_admin: KeycloakAdminDep) -> InvitationManager:
    return InvitationManager(db=db, keycloak_admin=keycloak_admin, redirect_uri=os.getenv("PORTAL_URL", "") + "/")

InvitationManagerDep = Annotated[InvitationManager, Depends(get_invitation_manager)]


def get_grantable(user: UserDep, manager: InvitationManagerDep) -> list[str]:
    return get_grantable_groups(user.roles, user.groups, manager.get_group_names())


def require_inviter(grantable: Annotated[list[str], Depends(get_grantable)]) -> list[str]:
    if not grantable:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to invite")
    return grantable

InviterDep = Annotated[list[str], Depends(require_inviter)]


def get_own_invitation(invitation_id: uuid.UUID, user: UserDep, manager: InvitationManagerDep) -> InvitationModel:
    """Return the invitation, if the user is an admin or sent it."""
    invitation = manager.get_invitation(invitation_id)
    if "admin" not in user.roles and invitation.created_by != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your invitation")
    return invitation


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


@app.get("/api/groups")
def get_groups(grantable: Annotated[list[str], Depends(get_grantable)]) -> list[str]:
    return grantable


@app.get("/api/invitations", dependencies=[Depends(require_inviter)])
def get_invitations(user: UserDep, manager: InvitationManagerDep) -> list[InvitationDetails]:
    with db_transaction(manager.db):
        invitations = manager.get_invitations(None if "admin" in user.roles else user.id)

    return [InvitationDetails.model_validate(i) for i in invitations]


@app.post("/api/invitations")
def post_invitation(
    create: InvitationCreate,
    grantable: InviterDep,
    user: UserDep,
    manager: InvitationManagerDep,
) -> InvitationDetails:
    forbidden = set(create.groups) - set(grantable)
    if forbidden:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Not allowed to invite to: {', '.join(sorted(forbidden))}",
        )

    with db_transaction(manager.db):
        invitation = manager.create_invitation(create, user.id)

    return InvitationDetails.model_validate(invitation)


@app.post("/api/invitations/{invitation_id}/resend")
def resend_invitation(
    invitation: Annotated[InvitationModel, Depends(get_own_invitation)],
    manager: InvitationManagerDep,
) -> InvitationDetails:
    with db_transaction(manager.db):
        invitation = manager.resend_invitation(invitation.id)

    return InvitationDetails.model_validate(invitation)


@app.delete("/api/invitations/{invitation_id}")
def delete_invitation(
    invitation: Annotated[InvitationModel, Depends(get_own_invitation)],
    manager: InvitationManagerDep,
) -> InvitationDetails:
    with db_transaction(manager.db):
        invitation = manager.revoke_invitation(invitation.id)

    return InvitationDetails.model_validate(invitation)


error_handlers = {
    InvitationAlreadyExistsError: 409,
    InvitationNotFoundError: 404,
    InvitationValidationError: 400,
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
