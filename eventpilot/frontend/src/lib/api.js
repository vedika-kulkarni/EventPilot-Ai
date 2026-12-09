import axios from "axios";

export const API = process.env.REACT_APP_BACKEND_URL || "http://localhost:8001";
const http = axios.create({ baseURL: `${API}/api`, timeout: 130000 });

/** Turn an API failure into a sentence the person can act on. */
export function errorMessage(e) {
  if (e.response?.status === 429) return "You're planning too fast. Wait a few seconds and try again.";
  if (e.response?.status === 503) return e.response.data?.detail || "The planner is busy. Try again shortly.";
  return e.response?.data?.detail || e.message || "Something went wrong.";
}

export const getPlan = (id) => http.get(`/plans/${id}`).then((r) => r.data);
export const getInvite = (id) => http.get(`/plans/${id}/invite`).then((r) => r.data);
export const decide = (id, decision, key) =>
  http.post(`/plans/${id}/decision`, { decision }, { headers: { "X-Host-Key": key } }).then((r) => r.data);
export const sendRsvp = (id, body) => http.post(`/plans/${id}/rsvp`, body).then((r) => r.data);
export const exportUrl = (id, kind) => `${API}/api/plans/${id}/${kind}`;

/**
 * Create a plan and stream each agent step as it happens (Server-Sent Events).
 * onStep({node, log}) fires per step; resolves with the finished plan.
 */
export async function streamPlan(request, onStep, signal) {
  const res = await fetch(`${API}/api/plans/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ request }),
    signal,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const err = new Error(body.detail || `Request failed (${res.status})`);
    err.response = { status: res.status, data: body };
    throw err;
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) throw new Error("The connection closed before the plan finished.");
    buf += decoder.decode(value, { stream: true });
    let i;
    while ((i = buf.indexOf("\n\n")) >= 0) {
      const block = buf.slice(0, i);
      buf = buf.slice(i + 2);
      const event = /^event: (.*)$/m.exec(block)?.[1];
      const data = JSON.parse(/^data: (.*)$/m.exec(block)?.[1] || "{}");
      if (event === "step") onStep(data);
      if (event === "error") throw new Error(data.detail);
      if (event === "done") return data;
    }
  }
}
