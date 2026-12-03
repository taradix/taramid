"""Unit tests for the auth module."""

import time

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from taramid.auth import get_current_user_id, get_current_user_roles
from taramid.testing.keycloak import FakeKeycloakOpenID


def bearer(token):
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def test_get_current_user_id(keycloak_openid):
    """The user ID should be the subject of the token."""
    token = keycloak_openid.token(sub="user-1")
    assert get_current_user_id(bearer(token), keycloak_openid) == "user-1"


def test_get_current_user_roles(keycloak_openid):
    """The user roles should be the realm roles of the token."""
    token = keycloak_openid.token(realm_access={"roles": ["admin"]})
    assert get_current_user_roles(bearer(token), keycloak_openid) == ["admin"]


def test_get_current_user_roles_none(keycloak_openid):
    """A token without realm roles should have no roles."""
    token = keycloak_openid.token()
    assert get_current_user_roles(bearer(token), keycloak_openid) == []


@pytest.mark.parametrize("make_token", [
    pytest.param(lambda openid: FakeKeycloakOpenID().token(), id="other-key"),
    pytest.param(lambda openid: openid.token(exp=int(time.time()) - 3600), id="expired"),
    pytest.param(lambda openid: openid.token(aud="other-client"), id="other-audience"),
    pytest.param(lambda openid: "not-a-token", id="malformed"),
])
@pytest.mark.parametrize("dependency", [get_current_user_id, get_current_user_roles])
def test_invalid_token(dependency, make_token, keycloak_openid):
    """An invalid token should be unauthorized."""
    with pytest.raises(HTTPException) as excinfo:
        dependency(bearer(make_token(keycloak_openid)), keycloak_openid)
    assert excinfo.value.status_code == 401
