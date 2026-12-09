import { useEffect, useState } from "react";
import { createPlan, getMeta, getPlan, sendDecision } from "./api";
import EventForm from "./components/EventForm.jsx";
import AgentTrace from "./components/AgentTrace.jsx";
import ProposalCard from "./components/ProposalCard.jsx";
import FinalPlan from "./components/FinalPlan.jsx";

export default function App() {
  const [meta, setMeta] = useState(null);
  const [plan, setPlan] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    getMeta().then(setMeta).catch((e) => setError(e.message));
    const saved = localStorage.getItem("eventpilot_plan_id");   // resume a durable checkpoint
    if (saved) getPlan(saved).then(setPlan).catch(() => localStorage.removeItem("eventpilot_plan_id"));
  }, []);

  const run = async (fn) => {
    setBusy(true); setError("");
    try { const p = await fn(); setPlan(p); localStorage.setItem("eventpilot_plan_id", p.plan_id); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  };

  const reset = () => { localStorage.removeItem("eventpilot_plan_id"); setPlan(null); };

  return (
    <main className="max-w-6xl mx-auto px-4 py-8 space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-extrabold text-indigo-700">EventPilot AI</h1>
          <p className="text-slate-500">Six cooperating agents plan your event — you approve every step.</p>
        </div>
        {plan && <button onClick={reset} className="text-sm text-indigo-600 hover:underline">New event</button>}
      </header>

      {error && <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-3">{error}</div>}

      {!plan && meta && <EventForm meta={meta} loading={busy} onSubmit={(body) => run(() => createPlan(body))} />}

      {plan && (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="lg:col-span-2">
            {plan.status === "awaiting_approval" && (
              <ProposalCard key={plan.revision} plan={plan} busy={busy}
                onDecision={(d) => run(() => sendDecision(plan.plan_id, d))} />
            )}
            {plan.status === "completed" && <FinalPlan plan={plan} />}
            {plan.status === "rejected" && (
              <div className="bg-white rounded-2xl shadow p-6">Plan rejected. Start a new event to try again.</div>
            )}
          </div>
          <AgentTrace trace={plan.trace} />
        </div>
      )}
    </main>
  );
}
