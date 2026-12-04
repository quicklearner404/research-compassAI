"""
Test-only Firebase token helpers.

Kept out of conftest.py on purpose: pytest imports conftest under its own
module name, so state defined there (like the signing key) would otherwise
exist twice when tests also import it directly.
"""

import time
from types import SimpleNamespace

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

TEST_PROJECT = "test-project"
TEST_KEY_ID = "test-key"
_PRIVATE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class StaticJWKS:
    """Stands in for PyJWKClient: one known RSA public key, no network."""

    def get_signing_key_from_jwt(self, token):
        if jwt.get_unverified_header(token).get("kid") != TEST_KEY_ID:
            raise jwt.PyJWKClientError("Unknown signing key")
        return SimpleNamespace(key=_PRIVATE_KEY.public_key())


def make_token(uid: str = "user-a", key=None, kid: str = TEST_KEY_ID, **overrides) -> str:
    """A Firebase-shaped ID token signed with the test key."""
    now = int(time.time())
    claims = {
        "iss": f"https://securetoken.google.com/{TEST_PROJECT}",
        "aud": TEST_PROJECT,
        "sub": uid,
        "iat": now,
        "exp": now + 3600,
        "email": f"{uid}@example.com",
    }
    claims.update(overrides)
    claims = {k: v for k, v in claims.items() if v is not None}
    return jwt.encode(claims, key or _PRIVATE_KEY, algorithm="RS256", headers={"kid": kid})




def auth_headers(uid: str = "user-a") -> dict:
    return {"Authorization": f"Bearer {make_token(uid)}"}
