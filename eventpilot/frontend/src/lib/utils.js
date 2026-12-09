import clsx from "clsx";
import { twMerge } from "tailwind-merge";

export const cn = (...a) => twMerge(clsx(a));

/** 1250000 -> "₹12.5 lakh", 7500 -> "₹7,500". Indian habit: lakh and crore. */
export function inr(n) {
  if (n == null) return "";
  if (n >= 1e7) return `₹${+(n / 1e7).toFixed(2)} crore`;
  if (n >= 1e5) return `₹${+(n / 1e5).toFixed(2)} lakh`;
  return `₹${n.toLocaleString("en-IN")}`;
}

export const inrFull = (n) => `₹${(n ?? 0).toLocaleString("en-IN")}`;

export const prettyDate = (iso) =>
  iso ? new Date(iso + "T00:00:00").toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long", year: "numeric" }) : "Date to be set";

// the host key proves you created the plan; it lives only in this browser
export const hostKey = (id) => localStorage.getItem(`festa.host.${id}`);
export const rememberPlan = (plan) => {
  if (plan.host_key) localStorage.setItem(`festa.host.${plan.id}`, plan.host_key);
  const list = JSON.parse(localStorage.getItem("festa.plans") || "[]").filter((p) => p.id !== plan.id);
  list.unshift({ id: plan.id, title: `${plan.requirements?.event_type ?? "Event"} in ${plan.requirements?.city ?? ""}`.trim(), at: Date.now() });
  localStorage.setItem("festa.plans", JSON.stringify(list.slice(0, 20)));
};
export const savedPlans = () => JSON.parse(localStorage.getItem("festa.plans") || "[]");
