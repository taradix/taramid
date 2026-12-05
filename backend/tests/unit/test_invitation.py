"""Unit tests for the invitation module."""

import uuid

import pytest
from hamcrest import assert_that, contains_exactly, greater_than, has_entries

from taramid.invitation import (
    InvitationAlreadyExistsError,
    InvitationCreate,
    InvitationNotFoundError,
    InvitationValidationError,
)
from taramid.models import InvitationModel


@pytest.fixture
def invitation_create(unique):
    """Return a request to invite a user to Grafana."""
    return InvitationCreate(
        email=unique("email"),
        first_name=unique("text"),
        last_name=unique("text"),
        groups=["grafana"],
    )


@pytest.fixture
def pending_invitation(invitation_create, invitation_manager):
    """Return a pending invitation with its Keycloak user."""
    invitation = invitation_manager.create_invitation(invitation_create, uuid.uuid4())
    invitation_manager.db.flush()
    return invitation


def test_invitation_manager_create_invitation(pending_invitation):
    """Creating an invitation should make it pending."""
    assert pending_invitation.status == "pending"


def test_invitation_manager_create_invitation_user(pending_invitation, keycloak_admin):
    """Creating an invitation should create the Keycloak user in the invited groups."""
    assert_that(keycloak_admin.users.values(), contains_exactly(
        has_entries(username=pending_invitation.email, groups=["grafana"], requiredActions=["UPDATE_PASSWORD"]),
    ))


def test_invitation_manager_create_invitation_email(pending_invitation, keycloak_admin):
    """Creating an invitation should have Keycloak email the link to set the password."""
    assert_that(keycloak_admin.emails, contains_exactly(
        has_entries(user_id=str(pending_invitation.user_id), actions=["UPDATE_PASSWORD"], client_id="portal"),
    ))


def test_invitation_manager_create_invitation_twice(pending_invitation, invitation_create, invitation_manager):
    """Creating an invitation twice for the same email should raise."""
    with pytest.raises(InvitationAlreadyExistsError):
        invitation_manager.create_invitation(invitation_create, uuid.uuid4())


def test_invitation_manager_create_invitation_existing_user(invitation_create, invitation_manager, keycloak_admin):
    """Creating an invitation for an existing Keycloak user should raise."""
    keycloak_admin.create_user({"username": invitation_create.email})
    with pytest.raises(InvitationAlreadyExistsError):
        invitation_manager.create_invitation(invitation_create, uuid.uuid4())


def test_invitation_manager_create_invitation_unknown_group(invitation_create, invitation_manager):
    """Creating an invitation to a group unknown to Keycloak should raise."""
    invitation_create.groups = ["unknown"]
    with pytest.raises(InvitationValidationError):
        invitation_manager.create_invitation(invitation_create, uuid.uuid4())


def test_invitation_manager_create_invitation_email_fails(invitation_create, invitation_manager, keycloak_admin):
    """Creating an invitation whose email fails should delete the Keycloak user."""
    keycloak_admin.email_error = RuntimeError("SMTP down")
    with pytest.raises(RuntimeError):
        invitation_manager.create_invitation(invitation_create, uuid.uuid4())
    assert keycloak_admin.users == {}


def test_invitation_manager_get_invitation_not_found(invitation_manager):
    """Getting an unknown invitation should raise."""
    with pytest.raises(InvitationNotFoundError):
        invitation_manager.get_invitation(uuid.uuid4())


def test_invitation_manager_get_invitations_created_by(pending_invitation, invitation_create, invitation_manager):
    """Getting the invitations of a creator should list only theirs."""
    invitation_create.email = f"other-{invitation_create.email}"
    invitation_manager.create_invitation(invitation_create, uuid.uuid4())
    invitation_manager.db.flush()
    invitations = invitation_manager.get_invitations(pending_invitation.created_by)
    assert_that(invitations, contains_exactly(pending_invitation))


def test_invitation_manager_get_invitation_accepted(pending_invitation, invitation_manager, keycloak_admin):
    """An invitation should be accepted once its user has set a password."""
    keycloak_admin.set_password(str(pending_invitation.user_id))
    assert invitation_manager.get_invitation(pending_invitation.id).status == "accepted"


def test_invitation_manager_get_invitation_deleted_user(pending_invitation, invitation_manager, keycloak_admin):
    """An invitation should be expired once its user is deleted from Keycloak."""
    keycloak_admin.delete_user(str(pending_invitation.user_id))
    assert invitation_manager.get_invitation(pending_invitation.id).status == "expired"


def test_invitation_manager_resend_invitation(pending_invitation, invitation_manager):
    """Resending a pending invitation should push back its expiry."""
    expires_at = pending_invitation.expires_at
    invitation = invitation_manager.resend_invitation(pending_invitation.id)
    assert_that(invitation.expires_at, greater_than(expires_at))


def test_invitation_manager_resend_invitation_email(pending_invitation, invitation_manager, keycloak_admin):
    """Resending a pending invitation should email the link again."""
    invitation_manager.resend_invitation(pending_invitation.id)
    assert len(keycloak_admin.emails) == 2


@pytest.mark.parametrize("method", ["resend_invitation", "revoke_invitation"])
def test_invitation_manager_not_pending(method, db_model, invitation_manager):
    """Acting on an invitation that is not pending should raise."""
    invitation = db_model(InvitationModel, status="accepted")
    with pytest.raises(InvitationValidationError):
        getattr(invitation_manager, method)(invitation.id)


def test_invitation_manager_revoke_invitation(pending_invitation, invitation_manager):
    """Revoking a pending invitation should expire it."""
    invitation = invitation_manager.revoke_invitation(pending_invitation.id)
    assert invitation.status == "expired"


def test_invitation_manager_revoke_invitation_user(pending_invitation, invitation_manager, keycloak_admin):
    """Revoking a pending invitation should delete its Keycloak user."""
    invitation_manager.revoke_invitation(pending_invitation.id)
    assert keycloak_admin.users == {}
