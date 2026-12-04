from backend.core.security import RateLimiter
from backend.tests.auth_helpers import auth_headers

HEADERS = auth_headers("sec-user")


def test_security_headers_on_every_response(client):
    for response in (client.get("/"), client.get("/sessions/")):
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert "default-src 'none'" in response.headers["content-security-policy"]


def test_cors_allows_only_configured_origin(client):
    preflight = {
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type",
    }
    allowed = client.options("/sessions/", headers={"Origin": "http://localhost:5173", **preflight})
    blocked = client.options("/sessions/", headers={"Origin": "https://evil.example", **preflight})

    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-origin" not in blocked.headers
    assert "access-control-allow-credentials" not in allowed.headers


def test_oversized_body_is_rejected_before_parsing(client):
    huge = "x" * (128 * 1024)

    response = client.post("/sessions/", json={"title": huge}, headers=HEADERS)

    assert response.status_code == 413


def test_input_lengths_are_validated(client):
    assert client.post("/sessions/", json={"title": ""}, headers=HEADERS).status_code == 422
    assert client.post("/sessions/", json={"title": "t" * 201}, headers=HEADERS).status_code == 422

    session = client.post("/sessions/", json={"title": "ok"}, headers=HEADERS).json()
    too_long = client.post(
        f"/sessions/{session['id']}/chat", json={"query": "q" * 2001}, headers=HEADERS
    )
    assert too_long.status_code == 422


def test_chat_is_rate_limited_per_user(client):
    from backend.api.sessions import chat_limiter

    other = auth_headers("sec-other")
    session = client.post("/sessions/", json={"title": "rl"}, headers=HEADERS).json()
    url = f"/sessions/{session['id']}/chat"

    codes = [client.post(url, json={"query": "hi"}, headers=HEADERS).status_code
             for _ in range(chat_limiter.limit + 1)]

    assert codes[:-1] == [200] * chat_limiter.limit
    assert codes[-1] == 429
    # Another user's budget is separate (404: the session is not theirs).
    assert client.post(url, json={"query": "hi"}, headers=other).status_code == 404


def test_rate_limiter_window_slides():
    now = [0.0]
    limiter = RateLimiter(limit=2, window=10, clock=lambda: now[0])

    assert limiter.hit("k") is None
    assert limiter.hit("k") is None
    assert limiter.hit("k") == 10
    now[0] = 10.5
    assert limiter.hit("k") is None
    assert limiter.hit("other") is None
