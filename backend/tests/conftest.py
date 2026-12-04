"""
Shared test setup.

Environment variables are set *before* any backend module is imported, so the
whole suite runs offline: no LLM calls, no API keys, and a throwaway database.
"""

import os
import tempfile

_tmp_dir = tempfile.mkdtemp(prefix="research-compass-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(_tmp_dir, 'test.db')}"
os.environ["USE_MOCK_LLM"] = "true"
os.environ.setdefault("LLM_PROVIDER", "huggingface")
os.environ["APP_ENV"] = "test"
os.environ["AUTH_MODE"] = "firebase"
os.environ["FIREBASE_PROJECT_ID"] = "test-project"

from types import SimpleNamespace  # noqa: E402

import pytest  # noqa: E402

from backend.core.auth import FirebaseTokenVerifier  # noqa: E402
from backend.tests.auth_helpers import TEST_PROJECT, StaticJWKS  # noqa: E402


@pytest.fixture
def test_verifier():
    return FirebaseTokenVerifier(TEST_PROJECT, jwks_client=StaticJWKS())


@pytest.fixture
def client(test_verifier):
    from fastapi.testclient import TestClient

    from backend.api.search import search_limiter
    from backend.api.sessions import chat_limiter
    from backend.app import app
    from backend.core.auth import get_token_verifier

    chat_limiter.reset()
    search_limiter.reset()
    app.dependency_overrides[get_token_verifier] = lambda: test_verifier
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def make_message():
    """Build a lightweight stand-in for a backend.models.Message row."""

    def _make(role: str, content: str):
        return SimpleNamespace(role=role, content=content)

    return _make
