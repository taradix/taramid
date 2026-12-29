"""Integration tests for the nginx service."""

import socket
import ssl

import pytest
from hamcrest import assert_that, contains_string, equal_to, has_entries, has_key, is_not
from pytest_xdocker.docker import docker
from pytest_xdocker.retry import retry


def test_nginx_proxies_keycloak(compose_env, nginx_client):
    """The nginx service should proxy Keycloak under /auth, which advertises its public issuer."""
    response = nginx_client.get("/auth/realms/taram/.well-known/openid-configuration")
    assert_that(response.json(), has_entries(
        issuer=f"https://{compose_env['SERVER_HOSTNAME']}/auth/realms/taram",
    ))


def test_nginx_proxies_health(nginx_client):
    """The nginx service should proxy /health to the API."""
    response = nginx_client.get("/health")
    assert_that(response.json(), has_entries(status="healthy"))


def test_nginx_denies_keycloak_admin_from_docker_gateway(nginx_client):
    """Clients that appear as the Docker bridge gateway should not reach the Keycloak admin."""
    response = nginx_client.get("/auth/admin/", headers={"X-Forwarded-For": "192.168.1.10"})
    assert response.status_code == 403


def test_nginx_api_accepts_keycloak_token(compose_env, nginx_client):
    """The API should accept an access token that Keycloak issues for the taramid client."""
    token = nginx_client.post("/auth/realms/taram/protocol/openid-connect/token", data={
        "grant_type": "client_credentials",
        "client_id": compose_env["KEYCLOAK_CLIENT_ID"],
        "client_secret": compose_env["KEYCLOAK_CLIENT_SECRET"],
    }).json()["access_token"]
    response = nginx_client.get("/api/groups", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200


@pytest.mark.parametrize("client_id, redirect_uri, status_code", [
    ("grafana", "{GRAFANA_URL}/login/generic_oauth", 200),
    ("grafana", "{GRAFANA_URL}/elsewhere", 400),
    ("taramid-frontend", "https://{SERVER_HOSTNAME}/invitations", 200),
    ("taramid-frontend", "https://elsewhere.test.local/", 400),
    ("portal", "{PORTAL_URL}/", 200),
    ("portal", "https://elsewhere.test.local/", 400),
    ("mail", "{MAIL_URL}/sso/callback", 200),
    ("mail", "{MAIL_URL}/elsewhere", 400),
    ("taramail-cli", "{MAIL_URL}/", 400),
    ("lists", "{LISTS_URL}/accounts/oidc/oidc/login/callback/", 200),
    ("lists", "{LISTS_URL}/elsewhere", 400),
    ("wiki", "{WIKI_URL}/index.php/Sp%C3%A9cial:PluggableAuthLogin", 200),
    ("wiki", "{WIKI_URL}/elsewhere", 400),
])
def test_nginx_keycloak_login_redirect(client_id, redirect_uri, status_code, compose_env, nginx_client):
    """Keycloak should start a client's login only for its redirect URIs."""
    response = nginx_client.get("/auth/realms/taram/protocol/openid-connect/auth", params={
        "client_id": client_id,
        "response_type": "code",
        "scope": "openid",
        "redirect_uri": redirect_uri.format(**compose_env),
        "code_challenge": "a" * 43,
        "code_challenge_method": "S256",
    })
    assert response.status_code == status_code


@pytest.mark.parametrize("post_logout_redirect_uri, status_code", [
    ("{LISTS_URL}/", 302),
    ("{LISTS_URL}/elsewhere", 400),
])
def test_nginx_keycloak_lists_logout_redirect(post_logout_redirect_uri, status_code, compose_env, nginx_client):
    """Keycloak should sign out of the lists only toward their post-logout redirect URI."""
    post_logout_redirect_uri = post_logout_redirect_uri.format(**compose_env)
    response = nginx_client.get("/auth/realms/taram/protocol/openid-connect/logout", params={
        "client_id": "lists",
        "post_logout_redirect_uri": post_logout_redirect_uri,
    })
    assert response.status_code == status_code
    if status_code == 302:
        assert response.headers["location"] == post_logout_redirect_uri


@pytest.mark.parametrize("origin, allowed", [
    ("{PORTAL_URL}", True),
    ("https://elsewhere.test.local", False),
])
def test_nginx_keycloak_portal_token_cors(origin, allowed, compose_env, nginx_client):
    """Keycloak should let only the portal's origin read token responses from the browser."""
    origin = origin.format(**compose_env)
    response = nginx_client.post("/auth/realms/taram/protocol/openid-connect/token", headers={"Origin": origin}, data={
        "grant_type": "authorization_code",
        "client_id": "portal",
        "code": "invalid",
        "redirect_uri": f"{origin}/",
    })
    assert (response.headers.get("access-control-allow-origin") == origin) is allowed


def test_nginx_leaves_keycloak_framing_to_keycloak(nginx_client):
    """nginx should not forbid framing under /auth/, where Keycloak serves pages meant for other sites' iframes."""
    response = nginx_client.get("/auth/realms/taram/protocol/openid-connect/3p-cookies/step1.html")
    assert "x-frame-options" not in response.headers


def test_nginx_sets_hsts_with_preload(nginx_client):
    """The nginx service should send a preload-eligible HSTS header."""
    response = nginx_client.get("/")

    assert_that(response.headers, has_entries({
        "strict-transport-security": "max-age=31536000; includeSubDomains; preload",
    }))


def test_nginx_sets_csp_on_the_app(nginx_client):
    """The nginx service should send a Content-Security-Policy on the frontend."""
    response = nginx_client.get("/")

    assert_that(response.headers, has_entries({
        "content-security-policy": contains_string("default-src 'self'"),
    }))


def test_nginx_omits_csp_outside_the_app(nginx_client):
    """The app CSP should not leak onto proxied services such as Keycloak and the API."""
    response = nginx_client.get("/api/groups")

    assert_that(response.headers, is_not(has_key("content-security-policy")))


def test_nginx_omits_deprecated_xss_protection(nginx_client):
    """The nginx service should not send the deprecated X-XSS-Protection header."""
    response = nginx_client.get("/")

    assert_that(response.headers, is_not(has_key("x-xss-protection")))


def _served_cert(ip):
    context = ssl._create_unverified_context()  # noqa: S323
    with socket.create_connection((ip, 443), timeout=10) as sock, context.wrap_socket(sock) as tls:
        return tls.getpeercert(binary_form=True)


def test_nginx_reloads_on_cert_change(nginx_service, certbot_service):
    """nginx should pick up a rotated certificate without a Docker-socket signal."""
    before = _served_cert(nginx_service.ip)

    # Overwrite the served certificate directly on the shared volume, bypassing
    # the deploy-hook, so only the in-container watcher can trigger the reload.
    rotate = (
        "openssl req -x509 -newkey rsa:2048 -nodes -days 1 "
        "-subj /CN=rotated.test.local "
        "-keyout /etc/letsencrypt/live/privkey.pem "
        "-out /etc/letsencrypt/live/fullchain.pem"
    )
    docker.exec_(certbot_service.name).with_command("sh", "-c", rotate).execute()

    retry(_served_cert, nginx_service.ip).until(is_not(equal_to(before)))
