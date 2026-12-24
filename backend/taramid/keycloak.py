"""Keycloak client factories."""

import os

from keycloak import KeycloakAdmin, KeycloakOpenID


def get_server_url(env=os.environ) -> str:
    """Return KEYCLOAK_URL with a trailing slash, which urljoin needs to keep its path.

    >>> get_server_url({"KEYCLOAK_URL": "http://keycloak:8080/auth"})
    'http://keycloak:8080/auth/'
    """
    return env.get("KEYCLOAK_URL", "").rstrip("/") + "/"


def get_keycloak_admin() -> KeycloakAdmin:
    return KeycloakAdmin(
        server_url=get_server_url(),
        realm_name=os.environ["KEYCLOAK_REALM"],
        client_id=os.environ["KEYCLOAK_CLIENT_ID"],
        client_secret_key=os.getenv("KEYCLOAK_CLIENT_SECRET"),
        verify=True,
    )


def get_keycloak_openid() -> KeycloakOpenID:
    return KeycloakOpenID(
        server_url=get_server_url(),
        client_id=os.environ["KEYCLOAK_CLIENT_ID"],
        realm_name=os.environ["KEYCLOAK_REALM"],
        client_secret_key=os.getenv("KEYCLOAK_CLIENT_SECRET"),
        verify=True,
    )
