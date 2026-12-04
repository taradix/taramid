"""Invitation management."""

import uuid
from datetime import UTC, datetime, timedelta

from attrs import define
from keycloak import KeycloakAdmin
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import NoResultFound

from taramid.db import DBSession
from taramid.models import InvitationModel


class InvitationError(Exception):
    """Base exception for invitation errors."""


class InvitationAlreadyExistsError(InvitationError):
    """Raised when an invitation already exists."""


class InvitationNotFoundError(InvitationError):
    """Raised when an invitation is not found."""


class InvitationValidationError(InvitationError):
    """Raised when an invitation is invalid."""


class InvitationExpiredError(InvitationError):
    """Raised when an invitation has expired."""


INVITATION_EXPIRY = timedelta(days=7)


class InvitationCreate(BaseModel):

    email: EmailStr
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    roles: list[str] = Field(..., min_length=1)


class InvitationDetails(BaseModel):

    model_config = {"from_attributes": True}

    id: uuid.UUID
    email: EmailStr
    first_name: str
    last_name: str
    roles: list[str]
    status: str
    expires_at: datetime
    accepted_at: datetime | None
    created: datetime
    created_by: uuid.UUID


@define(frozen=True)
class InvitationManager:

    db: DBSession
    keycloak_admin: KeycloakAdmin

    def get_invitation(self, invitation_id: uuid.UUID) -> InvitationModel:
        try:
            return self.db.scalars(
                select(InvitationModel)
                .where(InvitationModel.id == invitation_id)
            ).one()
        except NoResultFound as e:
            raise InvitationNotFoundError(f"Invitation {invitation_id} not found") from e

    def get_invitations(self) -> list[InvitationModel]:
        return list(self.db.scalars(select(InvitationModel)).all())

    def create_invitation(self, create: InvitationCreate, creator_id: uuid.UUID) -> InvitationModel:
        if self.db.scalar(
            select(InvitationModel)
            .where(InvitationModel.email == create.email)
            .limit(1)
        ):
            raise InvitationAlreadyExistsError(
                f"An invitation for {create.email} already exists"
            )

        self._validate_roles(create.roles)

        invitation = InvitationModel(
            email=create.email,
            first_name=create.first_name,
            last_name=create.last_name,
            roles=create.roles,
            created_by=creator_id,
            expires_at=datetime.now(UTC) + INVITATION_EXPIRY,
        )
        self.db.add(invitation)

        return invitation

    def resend_invitation(self, invitation_id: uuid.UUID) -> InvitationModel:
        invitation = self.get_invitation(invitation_id)
        if invitation.status != "pending":
            raise InvitationValidationError("Can only resend pending invitations")

        invitation.expires_at = datetime.now(UTC) + INVITATION_EXPIRY
        return invitation

    def revoke_invitation(self, invitation_id: uuid.UUID) -> InvitationModel:
        invitation = self.get_invitation(invitation_id)
        if invitation.status != "pending":
            raise InvitationValidationError("Can only revoke pending invitations")

        invitation.status = "expired"
        return invitation

    def accept_invitation(self, invitation_id: uuid.UUID, password: str) -> InvitationModel:
        invitation = self.get_invitation(invitation_id)
        if invitation.status != "pending":
            raise InvitationValidationError("Invitation is not pending")
        if invitation.expires_at < datetime.now(UTC):
            invitation.status = "expired"
            raise InvitationExpiredError("Invitation has expired")

        user_id = self.keycloak_admin.create_user({
            "email": invitation.email,
            "username": invitation.email,
            "firstName": invitation.first_name,
            "lastName": invitation.last_name,
            "enabled": True,
            "credentials": [{
                "type": "password",
                "value": password,
                "temporary": False,
            }],
        })

        self.keycloak_admin.assign_realm_roles(
            user_id=user_id,
            roles=[self.keycloak_admin.get_realm_role(name) for name in invitation.roles],
        )

        invitation.status = "accepted"
        invitation.accepted_at = datetime.now(UTC)
        return invitation

    def _validate_roles(self, roles: list[str]) -> None:
        """Validate that roles exist in Keycloak."""
        keycloak_roles = {r["name"] for r in self.keycloak_admin.get_realm_roles()}
        unknown = set(roles) - keycloak_roles
        if unknown:
            raise InvitationValidationError(f"Unknown roles: {', '.join(sorted(unknown))}")
