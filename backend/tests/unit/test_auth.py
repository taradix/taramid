"""Unit tests for the auth module."""

import time
import uuid

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from taramid.auth import get_current_user
from taramid.testing.keycloak import FakeKeycloakOpenID


def bearer(token):
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def test_get_current_user_id(keycloak_openid):
    """The user ID should be the subject of the token."""
    user_id = uuid.uuid4()
    token = keycloak_openid.token(sub=str(user_id))
    assert get_current_user(bearer(token), keycloak_openid).id == user_id


def test_get_current_user_roles(keycloak_openid):
    """The user roles should be the realm roles of the token."""
    token = keycloak_openid.token(realm_access={"roles": ["admin"]})
    assert get_current_user(bearer(token), keycloak_openid).roles == ["admin"]


def test_get_current_user_groups(keycloak_openid):
    """The user groups should be the groups claim of the token."""
    token = keycloak_openid.token(groups=["grafana"])
    assert get_current_user(bearer(token), keycloak_openid).groups == ["grafana"]


def test_get_current_user_none(keycloak_openid):
    """A token without roles or groups should have none."""
    user = get_current_user(bearer(keycloak_openid.token()), keycloak_openid)
    assert (user.roles, user.groups) == ([], [])


@pytest.mark.parametrize("make_token", [
    pytest.param(lambda openid: FakeKeycloakOpenID().token(), id="other-key"),
    pytest.param(lambda openid: openid.token(exp=int(time.time()) - 3600), id="expired"),
    pytest.param(lambda openid: openid.token(aud="other-client"), id="other-audience"),
    pytest.param(lambda openid: "not-a-token", id="malformed"),
])
def test_invalid_token(make_token, keycloak_openid):
    """An invalid token should be unauthorized."""
    with pytest.raises(HTTPException) as excinfo:
        get_current_user(bearer(make_token(keycloak_openid)), keycloak_openid)
    assert excinfo.value.status_code == 401
