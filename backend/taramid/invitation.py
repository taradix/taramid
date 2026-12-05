"""Invitation management."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal

from attrs import define
from keycloak import KeycloakAdmin
from keycloak.exceptions import KeycloakGetError, KeycloakPostError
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


INVITATION_EXPIRY = timedelta(days=7)


def get_grantable_groups(roles: list[str], groups: list[str], realm_groups: list[str]) -> list[str]:
    """Return the realm groups a user may invite to.

    Realm admins may invite to every group, and members of <service>-admin
    to <service> and <service>-admin.

    >>> get_grantable_groups(["admin"], [], ["grafana", "mail"])
    ['grafana', 'mail']
    >>> get_grantable_groups([], ["grafana-admin", "mail"], ["grafana", "grafana-admin", "mail", "mail-admin"])
    ['grafana', 'grafana-admin']
    """
    if "admin" in roles:
        return sorted(realm_groups)

    services = {group.removesuffix("-admin") for group in groups if group.endswith("-admin")}
    return sorted(group for group in realm_groups if group.removesuffix("-admin") in services)


class InvitationCreate(BaseModel):

    email: EmailStr
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    groups: list[str] = Field(..., min_length=1)
    locale: Literal["en", "fr"] = "en"


class InvitationDetails(BaseModel):

    model_config = {"from_attributes": True}

    id: uuid.UUID
    email: EmailStr
    first_name: str
    last_name: str
    groups: list[str]
    status: str
    expires_at: datetime
    accepted_at: datetime | None
    created: datetime
    created_by: uuid.UUID


@define(frozen=True)
class InvitationManager:

    db: DBSession
    keycloak_admin: KeycloakAdmin
    redirect_uri: str = ""

    def get_group_names(self) -> list[str]:
        return [group["name"] for group in self.keycloak_admin.get_groups()]

    def get_invitation(self, invitation_id: uuid.UUID) -> InvitationModel:
        try:
            invitation = self.db.scalars(
                select(InvitationModel)
                .where(InvitationModel.id == invitation_id)
            ).one()
        except NoResultFound as e:
            raise InvitationNotFoundError(f"Invitation {invitation_id} not found") from e

        return self._refresh(invitation)

    def get_invitations(self, created_by: uuid.UUID | None = None) -> list[InvitationModel]:
        query = select(InvitationModel).order_by(InvitationModel.created.desc())
        if created_by:
            query = query.where(InvitationModel.created_by == created_by)
        return [self._refresh(invitation) for invitation in self.db.scalars(query)]

    def create_invitation(self, create: InvitationCreate, creator_id: uuid.UUID) -> InvitationModel:
        if self.db.scalar(
            select(InvitationModel)
            .where(InvitationModel.email == create.email)
            .limit(1)
        ):
            raise InvitationAlreadyExistsError(
                f"An invitation for {create.email} already exists"
            )

        group_ids = {group["name"]: group["id"] for group in self.keycloak_admin.get_groups()}
        unknown = set(create.groups) - set(group_ids)
        if unknown:
            raise InvitationValidationError(f"Unknown groups: {', '.join(sorted(unknown))}")

        try:
            user_id = self.keycloak_admin.create_user({
                "email": create.email,
                "username": create.email,
                "firstName": create.first_name,
                "lastName": create.last_name,
                "enabled": True,
                "emailVerified": True,
                "requiredActions": ["UPDATE_PASSWORD"],
                "attributes": {"locale": [create.locale]},
            })
        except KeycloakPostError as e:
            if e.response_code == 409:
                raise InvitationAlreadyExistsError(f"A user with {create.email} already exists") from e
            raise

        try:
            for name in create.groups:
                self.keycloak_admin.group_user_add(user_id, group_ids[name])
            self._send_email(user_id)
        except Exception:
            self.keycloak_admin.delete_user(user_id)
            raise

        invitation = InvitationModel(
            email=create.email,
            first_name=create.first_name,
            last_name=create.last_name,
            groups=create.groups,
            user_id=uuid.UUID(user_id),
            created_by=creator_id,
            expires_at=datetime.now(UTC) + INVITATION_EXPIRY,
        )
        self.db.add(invitation)

        return invitation

    def resend_invitation(self, invitation_id: uuid.UUID) -> InvitationModel:
        invitation = self.get_invitation(invitation_id)
        if invitation.status != "pending":
            raise InvitationValidationError("Can only resend pending invitations")

        self._send_email(str(invitation.user_id))
        invitation.expires_at = datetime.now(UTC) + INVITATION_EXPIRY
        return invitation

    def revoke_invitation(self, invitation_id: uuid.UUID) -> InvitationModel:
        invitation = self.get_invitation(invitation_id)
        if invitation.status != "pending":
            raise InvitationValidationError("Can only revoke pending invitations")

        if invitation.user_id:
            self.keycloak_admin.delete_user(str(invitation.user_id))
        invitation.status = "expired"
        return invitation

    def _send_email(self, user_id: str) -> None:
        """Have Keycloak email the link to set the password."""
        self.keycloak_admin.send_update_account(
            user_id=user_id,
            payload=["UPDATE_PASSWORD"],
            client_id="portal",
            lifespan=int(INVITATION_EXPIRY.total_seconds()),
            redirect_uri=self.redirect_uri,
        )

    def _refresh(self, invitation: InvitationModel) -> InvitationModel:
        """Mark a pending invitation accepted once its user has set a password, or expired once deleted."""
        if invitation.status == "pending" and invitation.user_id:
            try:
                user = self.keycloak_admin.get_user(str(invitation.user_id))
            except KeycloakGetError as e:
                if e.response_code != 404:
                    raise
                invitation.status = "expired"
                return invitation
            if "UPDATE_PASSWORD" not in user.get("requiredActions", []):
                invitation.status = "accepted"
                invitation.accepted_at = datetime.now(UTC)
        return invitation
