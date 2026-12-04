"""Integration tests for the nginx service."""

import pytest
from hamcrest import assert_that, has_entries


def test_nginx_proxies_keycloak(env_vars, nginx_client):
    """The nginx service should proxy Keycloak under /auth, which advertises its public issuer."""
    response = nginx_client.get("/auth/realms/taram/.well-known/openid-configuration")
    assert_that(response.json(), has_entries(
        issuer=f"https://{env_vars['SERVER_HOSTNAME']}/auth/realms/taram",
    ))


def test_nginx_denies_keycloak_admin_from_docker_gateway(nginx_client):
    """Clients that appear as the Docker bridge gateway should not reach the Keycloak admin."""
    response = nginx_client.get("/auth/admin/", headers={"X-Forwarded-For": "192.168.1.10"})
    assert response.status_code == 403


def test_nginx_api_accepts_keycloak_token(env_vars, nginx_client):
    """The API should accept an access token that Keycloak issues for the taramid client."""
    token = nginx_client.post("/auth/realms/taram/protocol/openid-connect/token", data={
        "grant_type": "client_credentials",
        "client_id": env_vars["KEYCLOAK_CLIENT_ID"],
        "client_secret": env_vars["KEYCLOAK_CLIENT_SECRET"],
    }).json()["access_token"]
    response = nginx_client.get("/api/invitations", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200


@pytest.mark.parametrize("path, status_code", [
    ("/login/generic_oauth", 200),
    ("/elsewhere", 400),
])
def test_nginx_keycloak_grafana_redirect(path, status_code, env_vars, nginx_client):
    """Keycloak should start the Grafana login only for its redirect URI."""
    response = nginx_client.get("/auth/realms/taram/protocol/openid-connect/auth", params={
        "client_id": "grafana",
        "response_type": "code",
        "scope": "openid",
        "redirect_uri": f"{env_vars['GRAFANA_URL']}{path}",
        "code_challenge": "a" * 43,
        "code_challenge_method": "S256",
    })
    assert response.status_code == status_code
