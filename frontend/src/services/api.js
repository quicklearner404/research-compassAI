import { auth } from "../lib/firebase";

const BASE_URL = import.meta.env.VITE_API_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

function getSessionPath(sessionId) {
  return encodeURIComponent(String(sessionId));
}

/**
 * fetch() against the backend with the signed-in user's Firebase ID token.
 * getIdToken() returns a cached token and refreshes it shortly before expiry.
 */
async function apiFetch(path, { method = "GET", body } = {}) {
  const headers = {};
  const user = auth.currentUser;

  if (user) {
    headers.Authorization = `Bearer ${await user.getIdToken()}`;
  }
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  return fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}

async function request(path, options, errorMessage) {
  const response = await apiFetch(path, options);

  if (!response.ok) {
    throw new Error(errorMessage);
  }

  return response.json();
}

export function createSession(title) {
  return request("/sessions/", { method: "POST", body: { title } }, "Failed to create session");
}

export function getSession(id) {
  return request(`/sessions/${getSessionPath(id)}`, {}, "Failed to load session");
}

export function getMessages(sessionId) {
  return request(
    `/sessions/${getSessionPath(sessionId)}/messages`,
    {},
    "Failed to load messages"
  );
}

export function chat(sessionId, query) {
  return request(
    `/sessions/${getSessionPath(sessionId)}/chat`,
    { method: "POST", body: { query } },
    "Chat request failed"
  );
}

export function getSessions() {
  return request("/sessions/", {}, "Failed to load sessions");
}
