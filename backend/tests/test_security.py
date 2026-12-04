from backend.core.security import RateLimiter
from backend.tests.auth_helpers import auth_headers

HEADERS = auth_headers("sec-user")


def test_security_headers_on_every_response(client):
    for response in (client.get("/"), client.get("/projects")):
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert "default-src 'none'" in response.headers["content-security-policy"]


def test_cors_allows_only_configured_origin(client):
    preflight = {
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type",
    }
    allowed = client.options("/projects", headers={"Origin": "http://localhost:5173", **preflight})
    blocked = client.options("/projects", headers={"Origin": "https://evil.example", **preflight})

    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-origin" not in blocked.headers
    assert "access-control-allow-credentials" not in allowed.headers


def test_oversized_body_is_rejected_before_parsing(client):
    huge = "x" * (128 * 1024)

    response = client.post("/projects", json={"title": huge}, headers=HEADERS)

    assert response.status_code == 413


def test_health_is_public(client):
    assert client.get("/").status_code == 200


def test_llm_requests_are_rate_limited_per_user(client):
    from backend.core.limits import llm_limiter

    project = client.post("/projects", json={"title": "rl"}, headers=HEADERS).json()
    url = f"/projects/{project['id']}/ask"

    # 409 (empty library) still counts: the limit applies before any work is done.
    codes = [client.post(url, json={"question": "why?"}, headers=HEADERS).status_code
             for _ in range(llm_limiter.limit + 1)]

    assert set(codes[:-1]) == {409}
    assert codes[-1] == 429
    assert "retry-after" in client.post(url, json={"question": "why?"}, headers=HEADERS).headers
    other = auth_headers("sec-other")
    assert client.post(url, json={"question": "why?"}, headers=other).status_code == 404


def test_rate_limiter_window_slides():
    now = [0.0]
    limiter = RateLimiter(limit=2, window=10, clock=lambda: now[0])

    assert limiter.hit("k") is None
    assert limiter.hit("k") is None
    assert limiter.hit("k") == 10
    now[0] = 10.5
    assert limiter.hit("k") is None
    assert limiter.hit("other") is None
