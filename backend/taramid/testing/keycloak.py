"""Keycloak fakes."""

import time
import uuid

from attrs import define, field
from jwcrypto import jwk, jwt
from keycloak import KeycloakOpenID
from keycloak.exceptions import KeycloakGetError, KeycloakPostError


@define
class FakeKeycloakAdmin:
    """In-memory KeycloakAdmin for the calls taramid makes."""

    groups: dict[str, str] = field(factory=lambda: {
        name: str(uuid.uuid4()) for name in ["grafana", "grafana-admin", "mail", "mail-admin"]
    })
    users: dict[str, dict] = field(factory=dict)
    emails: list[dict] = field(factory=list)
    email_error: Exception | None = None

    def get_groups(self):
        return [{"id": group_id, "name": name} for name, group_id in self.groups.items()]

    def create_user(self, payload):
        if any(user["username"] == payload["username"] for user in self.users.values()):
            raise KeycloakPostError(response_code=409)
        user_id = str(uuid.uuid4())
        self.users[user_id] = {**payload, "groups": []}
        return user_id

    def get_user(self, user_id):
        if user_id not in self.users:
            raise KeycloakGetError(response_code=404)
        return self.users[user_id]

    def delete_user(self, user_id):
        del self.users[user_id]

    def group_user_add(self, user_id, group_id):
        name = next(name for name, gid in self.groups.items() if gid == group_id)
        self.users[user_id]["groups"].append(name)

    def send_update_account(self, user_id, payload, client_id=None, lifespan=None, redirect_uri=None):
        if self.email_error:
            raise self.email_error
        self.emails.append({"user_id": user_id, "actions": payload, "client_id": client_id, "redirect_uri": redirect_uri})

    def set_password(self, user_id):
        """Complete the email link like the invited user would."""
        self.users[user_id]["requiredActions"] = []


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
