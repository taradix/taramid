"""Integration tests for the Keycloak service."""

import uuid

from hamcrest import assert_that, has_item, has_entries
from keycloak import KeycloakAdmin


def test_keycloak_service_account_creates_user_with_role(env_vars, keycloak_service):
    """The taramid service account should create users and assign them realm roles."""
    admin = KeycloakAdmin(
        server_url=f"http://{keycloak_service.ip}:8080/auth/",
        realm_name=env_vars["KEYCLOAK_REALM"],
        client_id=env_vars["KEYCLOAK_CLIENT_ID"],
        client_secret_key=env_vars["KEYCLOAK_CLIENT_SECRET"],
    )
    email = f"{uuid.uuid4()}@test.local"
    user_id = admin.create_user({"email": email, "username": email, "enabled": True})
    admin.assign_realm_roles(user_id=user_id, roles=[admin.get_realm_role("user")])

    assert_that(admin.get_realm_roles_of_user(user_id), has_item(has_entries(name="user")))
