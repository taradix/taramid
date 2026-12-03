"""Testing fixtures."""

import pytest
from fastapi.testclient import TestClient

from taramid.api import app
from taramid.deps import get_db
from taramid.invitation import InvitationManager
from taramid.keycloak import get_keycloak_admin, get_keycloak_openid
from taramid.testing.keycloak import FakeKeycloakAdmin, FakeKeycloakOpenID


@pytest.fixture
def keycloak_admin():
    """Keycloak admin fixture."""
    return FakeKeycloakAdmin()


@pytest.fixture(scope="session")
def keycloak_openid():
    """Keycloak OpenID fixture, for the session since auth caches the realm key."""
    return FakeKeycloakOpenID()


@pytest.fixture
def invitation_manager(db_session, keycloak_admin):
    """Invitation manager fixture."""
    return InvitationManager(db=db_session, keycloak_admin=keycloak_admin)


@pytest.fixture
def api_app(db_session, keycloak_admin, keycloak_openid):
    """API testing app."""
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_keycloak_admin] = lambda: keycloak_admin
    app.dependency_overrides[get_keycloak_openid] = lambda: keycloak_openid
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
