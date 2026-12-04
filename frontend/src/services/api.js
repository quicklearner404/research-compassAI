import { auth } from "../lib/firebase";
import { createSSEParser } from "../utils/sse";

const BASE_URL = import.meta.env.VITE_API_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

/**
 * fetch() against the backend with the signed-in user's Firebase ID token.
 * getIdToken() returns a cached token and refreshes it shortly before expiry.
 */
async function apiFetch(path, { method = "GET", body, signal } = {}) {
  const headers = {};
  const user = auth?.currentUser;

  if (user) {
    headers.Authorization = `Bearer ${await user.getIdToken()}`;
  }
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  return fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    signal,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}

async function errorFrom(response, fallback) {
  let message = fallback;
  try {
    const data = await response.json();
    if (typeof data.detail === "string") message = data.detail;
  } catch {
    // keep the fallback message
  }
  if (response.status === 429) message = "You're going a bit fast. Wait a moment and try again.";
  return new ApiError(message, response.status);
}

async function request(path, options = {}, fallback = "Request failed") {
  const response = await apiFetch(path, options);
  if (!response.ok) throw await errorFrom(response, fallback);
  if (response.status === 204) return null;
  return response.json();
}

const id = (value) => encodeURIComponent(String(value));

// ---------------------------------------------------------------- projects

export const listProjects = () => request("/projects", {}, "Failed to load projects");

export const getProject = (projectId) =>
  request(`/projects/${id(projectId)}`, {}, "Failed to load project");

export const createProject = (title, description = "") =>
  request("/projects", { method: "POST", body: { title, description } }, "Failed to create project");

export const updateProject = (projectId, changes) =>
  request(`/projects/${id(projectId)}`, { method: "PATCH", body: changes }, "Failed to update project");

export const deleteProject = (projectId) =>
  request(`/projects/${id(projectId)}`, { method: "DELETE" }, "Failed to delete project");

// ---------------------------------------------------------------- search

export const searchPapers = (query, limit = 20) =>
  request(`/search?${new URLSearchParams({ q: query, limit })}`, {}, "Search failed");

// ---------------------------------------------------------------- library

export const listLibrary = (projectId) =>
  request(`/projects/${id(projectId)}/papers`, {}, "Failed to load library");

export const savePaper = (projectId, paper) =>
  request(`/projects/${id(projectId)}/papers`, { method: "POST", body: toPaperIn(paper) }, "Failed to save paper");

export const updatePaperNotes = (projectId, paperId, notes) =>
  request(
    `/projects/${id(projectId)}/papers/${id(paperId)}`,
    { method: "PATCH", body: { notes } },
    "Failed to save notes"
  );

export const removePaper = (projectId, paperId) =>
  request(`/projects/${id(projectId)}/papers/${id(paperId)}`, { method: "DELETE" }, "Failed to remove paper");

function toPaperIn(paper) {
  const fields = ["title", "authors", "year", "venue", "abstract", "doi", "arxiv_id", "url", "pdf_url", "citation_count"];
  return Object.fromEntries(fields.map((f) => [f, paper[f] ?? null]).filter(([, v]) => v !== null));
}

export async function downloadBibtex(projectId) {
  const response = await apiFetch(`/projects/${id(projectId)}/export/bibtex`);
  if (!response.ok) throw await errorFrom(response, "Export failed");

  const disposition = response.headers.get("Content-Disposition") || "";
  const filename = /filename="([^"]+)"/.exec(disposition)?.[1] || "references.bib";
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

// ---------------------------------------------------------------- ask

/**
 * Stream a grounded answer. Handlers: onSources(list), onDelta(text),
 * onDone(report), onError(message). Pass an AbortSignal to cancel.
 */
export async function askProject(projectId, { question, scope }, handlers, signal) {
  const response = await apiFetch(`/projects/${id(projectId)}/ask`, {
    method: "POST",
    body: { question, scope },
    signal,
  });
  if (!response.ok) throw await errorFrom(response, "Could not generate an answer");

  const parser = createSSEParser((event, data) => {
    if (event === "sources") handlers.onSources?.(data);
    else if (event === "delta") handlers.onDelta?.(data.text);
    else if (event === "done") handlers.onDone?.(data);
    else if (event === "error") handlers.onError?.(data.message);
  });

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    parser.feed(decoder.decode(value, { stream: true }));
  }
  parser.feed(decoder.decode());
  parser.flush();
}

// ---------------------------------------------------------------- legacy sessions

const sessionPath = (sessionId) => encodeURIComponent(String(sessionId));

export const createSession = (title) =>
  request("/sessions/", { method: "POST", body: { title } }, "Failed to create session");
export const getSession = (sessionId) => request(`/sessions/${sessionPath(sessionId)}`, {}, "Failed to load session");
export const getMessages = (sessionId) =>
  request(`/sessions/${sessionPath(sessionId)}/messages`, {}, "Failed to load messages");
export const chat = (sessionId, query) =>
  request(`/sessions/${sessionPath(sessionId)}/chat`, { method: "POST", body: { query } }, "Chat request failed");
export const getSessions = () => request("/sessions/", {}, "Failed to load sessions");
