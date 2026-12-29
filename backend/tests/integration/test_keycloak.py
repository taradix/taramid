"""Integration tests for the Keycloak service."""

import uuid

import httpx
from hamcrest import assert_that, has_entries, has_item, instance_of, starts_with
from keycloak import KeycloakAdmin


def test_keycloak_service_account_creates_user_in_group(compose_env, keycloak_service):
    """The taramid service account should create users in groups, as invitations do."""
    admin = KeycloakAdmin(
        server_url=f"http://{keycloak_service.ip}:8080/auth/",
        realm_name=compose_env["KEYCLOAK_REALM"],
        client_id=compose_env["KEYCLOAK_CLIENT_ID"],
        client_secret_key=compose_env["KEYCLOAK_CLIENT_SECRET"],
    )
    group_id = next(group["id"] for group in admin.get_groups() if group["name"] == "grafana")
    email = f"{uuid.uuid4()}@test.local"
    user_id = admin.create_user({"email": email, "username": email, "enabled": True})
    admin.group_user_add(user_id, group_id)

    assert_that(admin.get_user_groups(user_id), has_item(has_entries(name="grafana")))


def test_keycloak_login_uses_taram_theme(nginx_client):
    """The realm's login page should load the taram theme's stylesheet."""
    response = nginx_client.get("/auth/realms/taram/protocol/openid-connect/auth", params={
        "client_id": "taramid-frontend",
        "response_type": "code",
        "scope": "openid",
        "redirect_uri": "https://test.local/",
        "code_challenge": "a" * 43,
        "code_challenge_method": "S256",
    })
    assert "/login/taram/css/taram.css" in response.text


def test_keycloak_discovery_backchannel(compose_env, keycloak_service):
    """Discovery fetched on the compose network should send logins to the public URL, and token requests to Keycloak."""
    base_url = f"http://{keycloak_service.ip}:8080/auth"
    metadata = httpx.get(f"{base_url}/realms/taram/.well-known/openid-configuration").json()

    assert_that(metadata, has_entries(
        authorization_endpoint=starts_with(f"https://{compose_env['SERVER_HOSTNAME']}/auth/"),
        token_endpoint=starts_with(f"{base_url}/"),
        userinfo_endpoint=starts_with(f"{base_url}/"),
    ))


def test_keycloak_taramail_cli_device_authorization(compose_env, nginx_client):
    """The taramail CLI should start a device login as a public client, without a secret."""
    response = nginx_client.post("/auth/realms/taram/protocol/openid-connect/auth/device", data={
        "client_id": "taramail-cli",
    })
    assert_that(response.json(), has_entries(
        device_code=instance_of(str),
        user_code=instance_of(str),
        verification_uri_complete=starts_with(f"https://{compose_env['SERVER_HOSTNAME']}/auth/realms/taram/device"),
    ))
