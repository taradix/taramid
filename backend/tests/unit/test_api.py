"""Unit tests for the api module."""

import uuid

import pytest
from hamcrest import assert_that, contains_exactly, has_entries

from taramid.invitation import InvitationCreate

ADMIN_ID = uuid.uuid4()
GRAFANA_ADMIN_ID = uuid.uuid4()


def headers(keycloak_openid, **claims):
    return {"Authorization": f"Bearer {keycloak_openid.token(**claims)}"}


@pytest.fixture
def admin_headers(keycloak_openid):
    """Authorization headers for a realm admin."""
    return headers(keycloak_openid, sub=str(ADMIN_ID), realm_access={"roles": ["admin"]})


@pytest.fixture
def grafana_admin_headers(keycloak_openid):
    """Authorization headers for a member of grafana-admin."""
    return headers(keycloak_openid, sub=str(GRAFANA_ADMIN_ID), groups=["grafana-admin"])


@pytest.fixture
def user_headers(keycloak_openid):
    """Authorization headers for a user who may not invite."""
    return headers(keycloak_openid, groups=["grafana"])


@pytest.fixture
def invitation_json(unique):
    """Return the JSON to invite a user to Grafana."""
    return {
        "email": unique("email"),
        "first_name": unique("text"),
        "last_name": unique("text"),
        "groups": ["grafana"],
    }


@pytest.fixture
def admin_invitation(invitation_json, invitation_manager):
    """Return an invitation sent by the realm admin."""
    invitation = invitation_manager.create_invitation(InvitationCreate(**invitation_json), ADMIN_ID)
    invitation_manager.db.flush()
    return invitation


def test_api_health(api_app):
    """The health endpoint should report healthy."""
    assert api_app.get("/health").json() == {"status": "healthy"}


def test_api_invitations_get_anonymous(api_app):
    """Getting invitations without a token should be unauthorized."""
    assert api_app.get("/api/invitations").status_code == 401


@pytest.mark.parametrize("who, groups", [
    ("admin", ["grafana", "grafana-admin", "mail", "mail-admin"]),
    ("grafana_admin", ["grafana", "grafana-admin"]),
    ("user", []),
])
def test_api_groups_get(who, groups, request, api_app):
    """Getting groups should list those the user may invite to."""
    response = api_app.get("/api/groups", headers=request.getfixturevalue(f"{who}_headers"))
    assert response.json() == groups


def test_api_invitations_get(admin_invitation, api_app, admin_headers):
    """Getting invitations as an admin should list all of them."""
    response = api_app.get("/api/invitations", headers=admin_headers)
    assert_that(response.json(), contains_exactly(has_entries(email=admin_invitation.email)))


def test_api_invitations_get_own(admin_invitation, api_app, grafana_admin_headers):
    """Getting invitations as a service admin should list only theirs."""
    response = api_app.get("/api/invitations", headers=grafana_admin_headers)
    assert response.json() == []


def test_api_invitations_get_user(api_app, user_headers):
    """Getting invitations as a user who may not invite should be forbidden."""
    assert api_app.get("/api/invitations", headers=user_headers).status_code == 403


def test_api_invitations_post(invitation_json, api_app, grafana_admin_headers):
    """Posting an invitation to a grantable group should create it pending."""
    response = api_app.post("/api/invitations", json=invitation_json, headers=grafana_admin_headers)
    assert_that(response.json(), has_entries(email=invitation_json["email"], groups=["grafana"], status="pending"))


def test_api_invitations_post_other_service(invitation_json, api_app, grafana_admin_headers):
    """Posting an invitation to another service's group should be forbidden."""
    invitation_json["groups"] = ["mail"]
    response = api_app.post("/api/invitations", json=invitation_json, headers=grafana_admin_headers)
    assert response.status_code == 403


def test_api_invitations_post_user(invitation_json, api_app, user_headers):
    """Posting an invitation as a user who may not invite should be forbidden."""
    response = api_app.post("/api/invitations", json=invitation_json, headers=user_headers)
    assert response.status_code == 403


def test_api_invitations_post_twice(invitation_json, api_app, admin_headers):
    """Posting the same invitation twice should conflict."""
    api_app.post("/api/invitations", json=invitation_json, headers=admin_headers)
    response = api_app.post("/api/invitations", json=invitation_json, headers=admin_headers)
    assert response.status_code == 409


def test_api_invitations_resend(admin_invitation, api_app, admin_headers):
    """Resending an invitation should keep it pending."""
    response = api_app.post(f"/api/invitations/{admin_invitation.id}/resend", headers=admin_headers)
    assert_that(response.json(), has_entries(status="pending"))


def test_api_invitations_resend_other(admin_invitation, api_app, grafana_admin_headers):
    """Resending someone else's invitation as a service admin should be forbidden."""
    response = api_app.post(f"/api/invitations/{admin_invitation.id}/resend", headers=grafana_admin_headers)
    assert response.status_code == 403


def test_api_invitations_delete(admin_invitation, api_app, admin_headers):
    """Deleting an invitation should expire it."""
    response = api_app.delete(f"/api/invitations/{admin_invitation.id}", headers=admin_headers)
    assert_that(response.json(), has_entries(status="expired"))


def test_api_invitations_delete_not_found(api_app, admin_headers):
    """Deleting an unknown invitation should be not found."""
    response = api_app.delete(f"/api/invitations/{uuid.uuid4()}", headers=admin_headers)
    assert response.status_code == 404
