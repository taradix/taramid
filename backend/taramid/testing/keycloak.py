"""Keycloak fakes."""

import time
import uuid

from attrs import define, field
from jwcrypto import jwk, jwt
from keycloak import KeycloakOpenID


@define
class FakeKeycloakAdmin:
    """In-memory KeycloakAdmin for the calls taramid makes."""

    realm_roles: list[str] = field(factory=lambda: ["user", "admin"])
    users: dict[str, dict] = field(factory=dict)

    def get_realm_roles(self):
        return [self.get_realm_role(name) for name in self.realm_roles]

    def get_realm_role(self, role_name):
        return {"id": f"id-{role_name}", "name": role_name}

    def create_user(self, payload):
        user_id = str(uuid.uuid4())
        self.users[user_id] = {**payload, "realmRoles": []}
        return user_id

    def assign_realm_roles(self, user_id, roles):
        """Keycloak finds roles by id, so roles without one fail like there."""
        self.users[user_id]["realmRoles"].extend(role["id"].removeprefix("id-") for role in roles)


class FakeKeycloakOpenID(KeycloakOpenID):
    """KeycloakOpenID with a local signing key instead of a Keycloak server."""

    def __init__(self, realm_name="taram", client_id="taramid"):
        super().__init__(server_url="http://keycloak.test", realm_name=realm_name, client_id=client_id)
        self.key = jwk.JWK.generate(kty="RSA", size=2048)

    def public_key(self):
        """Return the public key like Keycloak does: the PEM body, without the armor."""
        pem = self.key.export_to_pem()
        return b"".join(pem.splitlines()[1:-1]).decode()

    def token(self, **claims):
        """Return an access token signed with the local key."""
        now = int(time.time())
        claims = {"sub": str(uuid.uuid4()), "aud": self.client_id, "iat": now, "exp": now + 300, **claims}
        token = jwt.JWT(header={"alg": "RS256"}, claims=claims)
        token.make_signed_token(self.key)
        return token.serialize()
