"""Authentication layer for JWT validation via Keycloak."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwcrypto import jwk
from keycloak import KeycloakOpenID

from taramid.deps import KeycloakOpenIDDep


class AuthError(Exception):
    """Base exception for auth errors."""


class InvalidTokenError(AuthError):
    """Raised when a JWT token is invalid."""


_security = HTTPBearer()
_public_key_cache: dict[str, jwk.JWK] = {}


def get_public_key(openid: KeycloakOpenID) -> jwk.JWK:
    """Return the Keycloak realm public key, cached per realm."""
    realm = openid.realm_name
    if realm not in _public_key_cache:
        pem = f"-----BEGIN PUBLIC KEY-----\n{openid.public_key()}\n-----END PUBLIC KEY-----"
        _public_key_cache[realm] = jwk.JWK.from_pem(pem.encode())
    return _public_key_cache[realm]


def decode_token(token: str, openid: KeycloakOpenID) -> dict:
    """Decode a JWT token using the Keycloak realm public key."""
    try:
        return openid.decode_token(
            token,
            key=get_public_key(openid),
            check_claims={"aud": openid.client_id, "exp": None},
        )
    except Exception as e:
        raise InvalidTokenError("Invalid authentication credentials") from e


def get_current_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(_security)],
    openid: KeycloakOpenIDDep,
) -> str:
    """Return the user ID from the JWT token."""
    try:
        token_info = decode_token(credentials.credentials, openid)
    except InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        ) from e

    return token_info["sub"]


def get_current_user_roles(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(_security)],
    openid: KeycloakOpenIDDep,
) -> list[str]:
    """Return the realm roles from the JWT token."""
    try:
        token_info = decode_token(credentials.credentials, openid)
    except InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        ) from e

    return token_info.get("realm_access", {}).get("roles", [])
