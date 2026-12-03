"""Keycloak client factories."""

import os

from keycloak import KeycloakAdmin, KeycloakOpenID


def get_keycloak_admin() -> KeycloakAdmin:
    return KeycloakAdmin(
        server_url=os.getenv("KEYCLOAK_URL"),
        username=os.getenv("KEYCLOAK_ADMIN"),
        password=os.getenv("KEYCLOAK_ADMIN_PASSWORD"),
        realm_name=os.getenv("KEYCLOAK_REALM"),
        verify=True,
    )


def get_keycloak_openid() -> KeycloakOpenID:
    return KeycloakOpenID(
        server_url=os.getenv("KEYCLOAK_URL"),
        client_id=os.getenv("KEYCLOAK_CLIENT_ID"),
        realm_name=os.getenv("KEYCLOAK_REALM"),
        client_secret_key=os.getenv("KEYCLOAK_CLIENT_SECRET"),
        verify=True,
    )
