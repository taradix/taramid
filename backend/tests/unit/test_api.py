"""Unit tests for the api module."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from hamcrest import assert_that, contains_exactly, has_entries

from taramid.models import InvitationModel


@pytest.fixture
def admin_headers(keycloak_openid):
    """Authorization headers for an admin."""
    token = keycloak_openid.token(realm_access={"roles": ["admin"]})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def user_headers(keycloak_openid):
    """Authorization headers for a regular user."""
    token = keycloak_openid.token(realm_access={"roles": ["user"]})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def invitation(db_model, unique):
    """Return a pending invitation."""
    return db_model(
        InvitationModel,
        email=unique("email"),
        status="pending",
        roles=["user"],
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )


@pytest.fixture
def invitation_json(unique):
    """Return the JSON to invite a user."""
    return {
        "email": unique("email"),
        "first_name": unique("text"),
        "last_name": unique("text"),
        "roles": ["user"],
    }


def test_api_health(api_app):
    """The health endpoint should report healthy."""
    assert api_app.get("/health").json() == {"status": "healthy"}


def test_api_invitations_get_anonymous(api_app):
    """Getting invitations without a token should be unauthorized."""
    assert api_app.get("/api/invitations").status_code == 401


def test_api_invitations_get(invitation, api_app, user_headers):
    """Getting invitations should list them."""
    response = api_app.get("/api/invitations", headers=user_headers)
    assert_that(response.json(), contains_exactly(has_entries(email=invitation.email)))


def test_api_invitations_post(invitation_json, api_app, admin_headers):
    """Posting an invitation as an admin should create it pending."""
    response = api_app.post("/api/invitations", json=invitation_json, headers=admin_headers)
    assert_that(response.json(), has_entries(email=invitation_json["email"], status="pending"))


def test_api_invitations_post_user(invitation_json, api_app, user_headers):
    """Posting an invitation as a regular user should be forbidden."""
    response = api_app.post("/api/invitations", json=invitation_json, headers=user_headers)
    assert response.status_code == 403


def test_api_invitations_post_twice(invitation_json, api_app, admin_headers):
    """Posting the same invitation twice should conflict."""
    api_app.post("/api/invitations", json=invitation_json, headers=admin_headers)
    response = api_app.post("/api/invitations", json=invitation_json, headers=admin_headers)
    assert response.status_code == 409


def test_api_invitations_resend(invitation, api_app, admin_headers):
    """Resending an invitation should keep it pending."""
    response = api_app.post(f"/api/invitations/{invitation.id}/resend", headers=admin_headers)
    assert_that(response.json(), has_entries(status="pending"))


def test_api_invitations_delete(invitation, api_app, admin_headers):
    """Deleting an invitation should expire it."""
    response = api_app.delete(f"/api/invitations/{invitation.id}", headers=admin_headers)
    assert_that(response.json(), has_entries(status="expired"))


def test_api_invitations_delete_not_found(api_app, admin_headers):
    """Deleting an unknown invitation should be not found."""
    response = api_app.delete(f"/api/invitations/{uuid.uuid4()}", headers=admin_headers)
    assert response.status_code == 404


def test_api_invitations_accept(invitation, api_app, unique):
    """Accepting an invitation should mark it accepted."""
    response = api_app.post(f"/api/invitations/{invitation.id}/accept", json={"password": unique("password")})
    assert_that(response.json(), has_entries(status="accepted"))
