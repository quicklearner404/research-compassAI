"""
Request authentication.

The frontend signs users in with Firebase (Google) and sends the resulting
ID token as `Authorization: Bearer <token>`. The backend verifies that token
itself on every request, as Firebase documents for third-party backends:

- signature: RS256, against Google's published securetoken signing keys
- `aud` is our Firebase project id, `iss` is securetoken.google.com/<project>
- `exp`, `iat` and `sub` are present; `sub` (the Firebase uid) is non-empty

Only the algorithm is pinned (never taken from the token header), so
`alg: none` and HS256 key-confusion tokens are rejected.
"""

from dataclasses import dataclass
from functools import lru_cache

import logging

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

import config

logger = logging.getLogger(__name__)

GOOGLE_JWKS_URL = (
    "https://www.googleapis.com/service_accounts/v1/jwk/"
    "securetoken@system.gserviceaccount.com"
)
CLOCK_SKEW_SECONDS = 30
MAX_UID_LENGTH = 128


@dataclass(frozen=True)
class CurrentUser:
    uid: str
    email: str | None = None


DEV_USER = CurrentUser(uid="local-dev-user", email="dev@localhost")


class AuthError(Exception):
    """The token is missing, malformed, expired or not issued for us."""


class FirebaseTokenVerifier:

    def __init__(self, project_id: str, jwks_client=None):
        if not project_id:
            raise AuthError("FIREBASE_PROJECT_ID is not configured")
        self.project_id = project_id
        self.issuer = f"https://securetoken.google.com/{project_id}"
        self._jwks = jwks_client or jwt.PyJWKClient(
            GOOGLE_JWKS_URL, cache_keys=True, lifespan=3600
        )

    def verify(self, token: str) -> CurrentUser:
        try:
            signing_key = self._jwks.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                audience=self.project_id,
                issuer=self.issuer,
                leeway=CLOCK_SKEW_SECONDS,
                options={"require": ["exp", "iat", "sub", "aud", "iss"]},
            )
        except (jwt.PyJWTError, ValueError) as exc:
            raise AuthError("Invalid ID token") from exc

        uid = claims.get("sub")
        if not isinstance(uid, str) or not uid or len(uid) > MAX_UID_LENGTH:
            raise AuthError("Invalid subject claim")

        return CurrentUser(uid=uid, email=claims.get("email"))


@lru_cache(maxsize=1)
def _firebase_verifier() -> FirebaseTokenVerifier:
    return FirebaseTokenVerifier(config.FIREBASE_PROJECT_ID)


def get_token_verifier() -> FirebaseTokenVerifier | None:
    """The verifier for this deployment; None in dev auth mode."""
    if config.AUTH_MODE == "dev":
        return None
    try:
        return _firebase_verifier()
    except AuthError:
        logger.error("Auth is misconfigured: set FIREBASE_PROJECT_ID or AUTH_MODE=dev")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured",
        ) from None


_bearer = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    verifier: FirebaseTokenVerifier | None = Depends(get_token_verifier),
) -> CurrentUser:
    if verifier is None:
        return DEV_USER

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Not authenticated")

    try:
        return verifier.verify(credentials.credentials)
    except AuthError:
        raise _unauthorized("Invalid or expired credentials") from None
