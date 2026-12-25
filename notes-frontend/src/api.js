// const API_URL = "http://127.0.0.1:8000";
const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

async function request(path, options = {}) {
  const token = localStorage.getItem("token");
  const headers = { ...options.headers };
  if (token) headers.Authorization = `Bearer ${token}`;

  let res;
  try {
    res = await fetch(API_URL + path, { ...options, headers });
  } catch {
    throw new Error("Cannot reach the API. Is uvicorn running?");
  }

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    // FastAPI sends a string for HTTPException, a list for validation errors
    const detail = data?.detail;
    const message = Array.isArray(detail) ? detail[0].msg : detail;
    const error = new Error(message || "Something went wrong");
    error.status = res.status;
    throw error;
  }
  return data;
}

function sendJson(path, method, body) {
  return request(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export const register = (email, password) =>
  sendJson("/register", "POST", { email, password });

// /login expects form data, and the email goes in "username"
export const login = (email, password) =>
  request("/login", {
    method: "POST",
    body: new URLSearchParams({ username: email, password }),
  });

export const PAGE_SIZE = 20;
export const getNotes = (beforeId) =>
  request(`/notes?limit=${PAGE_SIZE}` + (beforeId ? `&before_id=${beforeId}` : ""));
export const createNote = (note) => sendJson("/notes", "POST", note);
export const updateNote = (id, note) => sendJson(`/notes/${id}`, "PUT", note);
export const deleteNote = (id) => request(`/notes/${id}`, { method: "DELETE" });
