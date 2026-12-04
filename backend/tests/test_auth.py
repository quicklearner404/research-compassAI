import time

import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

import config
from backend.core.auth import AuthError, FirebaseTokenVerifier
from backend.tests.auth_helpers import make_token

# --------------------------------------------------------------------------- #
# Token verification
# --------------------------------------------------------------------------- #

def test_valid_token_yields_user(test_verifier):
    user = test_verifier.verify(make_token("alice"))

    assert user.uid == "alice"
    assert user.email == "alice@example.com"


@pytest.mark.parametrize(
    "overrides",
    [
        {"exp": int(time.time()) - 3600},
        {"aud": "someone-elses-project"},
        {"iss": "https://securetoken.google.com/someone-elses-project"},
        {"sub": ""},
        {"sub": None},
        {"exp": None},
    ],
    ids=["expired", "wrong-audience", "wrong-issuer", "empty-subject", "no-subject", "no-expiry"],
)
def test_rejects_bad_claims(test_verifier, overrides):
    with pytest.raises(AuthError):
        test_verifier.verify(make_token(**overrides))


def test_rejects_token_signed_with_another_key(test_verifier):
    attacker_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    with pytest.raises(AuthError):
        test_verifier.verify(make_token(key=attacker_key))


def test_rejects_unsigned_token(test_verifier):
    import jwt

    unsigned = jwt.encode(
        {"sub": "alice", "aud": "test-project"}, key=None, algorithm="none",
        headers={"kid": "test-key"},
    )

    with pytest.raises(AuthError):
        test_verifier.verify(unsigned)


@pytest.mark.parametrize("token", ["", "garbage", "a.b.c"])
def test_rejects_malformed_tokens(test_verifier, token):
    with pytest.raises(AuthError):
        test_verifier.verify(token)


def test_verifier_requires_a_project_id():
    with pytest.raises(AuthError):
        FirebaseTokenVerifier("")


# --------------------------------------------------------------------------- #
# API enforcement
# --------------------------------------------------------------------------- #

PROTECTED = [
    ("get", "/projects"),
    ("post", "/projects"),
    ("get", "/projects/1"),
    ("patch", "/projects/1"),
    ("delete", "/projects/1"),
    ("get", "/projects/1/papers"),
    ("post", "/projects/1/papers"),
    ("get", "/projects/1/export/bibtex"),
    ("post", "/projects/1/ask"),
    ("get", "/search?q=transformers"),
]


@pytest.mark.parametrize("method,path", PROTECTED)
def test_routes_require_a_token(client, method, path):
    body = {"title": "x", "question": "xyz"} if method in {"post", "patch"} else None
    response = client.request(method.upper(), path, json=body)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_invalid_token_is_rejected(client):
    response = client.get("/projects", headers={"Authorization": "Bearer not-a-jwt"})

    assert response.status_code == 401


def test_dev_mode_needs_no_token(client, monkeypatch):
    monkeypatch.setattr(config, "AUTH_MODE", "dev")
    from backend.app import app
    from backend.core.auth import get_token_verifier

    app.dependency_overrides.pop(get_token_verifier, None)

    assert client.get("/projects").status_code == 200
