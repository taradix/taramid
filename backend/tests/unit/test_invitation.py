"""Unit tests for the invitation module."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from hamcrest import assert_that, contains_exactly, greater_than, has_entries

from taramid.invitation import (
    InvitationAlreadyExistsError,
    InvitationCreate,
    InvitationExpiredError,
    InvitationNotFoundError,
    InvitationValidationError,
)
from taramid.models import InvitationModel


@pytest.fixture
def invitation_create(unique):
    """Return a request to invite a user."""
    return InvitationCreate(
        email=unique("email"),
        first_name=unique("text"),
        last_name=unique("text"),
        roles=["user"],
    )


@pytest.fixture
def pending_invitation(db_model):
    """Return a pending invitation that expires in a day."""
    return db_model(
        InvitationModel,
        status="pending",
        roles=["user"],
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )


def test_invitation_manager_create_invitation(invitation_create, invitation_manager):
    """Creating an invitation should make it pending."""
    invitation = invitation_manager.create_invitation(invitation_create, uuid.uuid4())
    invitation_manager.db.flush()
    assert invitation.status == "pending"


def test_invitation_manager_create_invitation_twice(invitation_create, invitation_manager):
    """Creating an invitation twice for the same email should raise."""
    invitation_manager.create_invitation(invitation_create, uuid.uuid4())
    invitation_manager.db.flush()
    with pytest.raises(InvitationAlreadyExistsError):
        invitation_manager.create_invitation(invitation_create, uuid.uuid4())


def test_invitation_manager_create_invitation_unknown_role(invitation_create, invitation_manager):
    """Creating an invitation with a role unknown to Keycloak should raise."""
    invitation_create.roles = ["unknown"]
    with pytest.raises(InvitationValidationError):
        invitation_manager.create_invitation(invitation_create, uuid.uuid4())


def test_invitation_manager_get_invitation_not_found(invitation_manager):
    """Getting an unknown invitation should raise."""
    with pytest.raises(InvitationNotFoundError):
        invitation_manager.get_invitation(uuid.uuid4())


def test_invitation_manager_get_invitations(pending_invitation, invitation_manager):
    """Getting invitations should list the existing ones."""
    assert_that(invitation_manager.get_invitations(), contains_exactly(pending_invitation))


def test_invitation_manager_resend_invitation(pending_invitation, invitation_manager):
    """Resending a pending invitation should push back its expiry."""
    expires_at = pending_invitation.expires_at
    invitation = invitation_manager.resend_invitation(pending_invitation.id)
    assert_that(invitation.expires_at, greater_than(expires_at))


@pytest.mark.parametrize("method", ["resend_invitation", "revoke_invitation", "accept_invitation"])
def test_invitation_manager_not_pending(method, db_model, invitation_manager, unique):
    """Acting on an invitation that is not pending should raise."""
    invitation = db_model(InvitationModel, status="accepted")
    args = (unique("password"),) if method == "accept_invitation" else ()
    with pytest.raises(InvitationValidationError):
        getattr(invitation_manager, method)(invitation.id, *args)


def test_invitation_manager_revoke_invitation(pending_invitation, invitation_manager):
    """Revoking a pending invitation should expire it."""
    invitation = invitation_manager.revoke_invitation(pending_invitation.id)
    assert invitation.status == "expired"


def test_invitation_manager_accept_invitation(pending_invitation, invitation_manager, unique):
    """Accepting an invitation should mark it accepted."""
    invitation = invitation_manager.accept_invitation(pending_invitation.id, unique("password"))
    assert invitation.status == "accepted"


def test_invitation_manager_accept_invitation_user(pending_invitation, invitation_manager, keycloak_admin, unique):
    """Accepting an invitation should create the Keycloak user with the invited roles."""
    invitation_manager.accept_invitation(pending_invitation.id, unique("password"))
    assert_that(keycloak_admin.users.values(), contains_exactly(
        has_entries(username=pending_invitation.email, realmRoles=["user"]),
    ))


def test_invitation_manager_accept_invitation_expired(db_model, invitation_manager, unique):
    """Accepting an expired invitation should raise."""
    invitation = db_model(InvitationModel, status="pending", expires_at=datetime.now(UTC) - timedelta(days=1))
    with pytest.raises(InvitationExpiredError):
        invitation_manager.accept_invitation(invitation.id, unique("password"))
