const BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(BASE + path, { headers: { "Content-Type": "application/json" }, ...options });
  if (!res.ok) {
    let detail;
    try { detail = (await res.json()).detail; } catch { /* ignore */ }
    throw new Error(typeof detail === "string" ? detail : res.statusText);
  }
  return res.json();
}

export const getMeta = () => request("/meta");
export const createPlan = (body) => request("/plans", { method: "POST", body: JSON.stringify(body) });
export const getPlan = (id) => request(`/plans/${id}`);
export const sendDecision = (id, body) => request(`/plans/${id}/decision`, { method: "POST", body: JSON.stringify(body) });

export const money = (n) =>
  new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(n);
