import { useState } from "react";
import { money } from "../api";

export default function ProposalCard({ plan, onDecision, busy }) {
  const p = plan.proposal;
  const [budget, setBudget] = useState(p.budget);
  const [excluded, setExcluded] = useState([]);
  const pct = Math.min(100, (p.total_cost / p.budget) * 100);
  const toggleEx = (id) => setExcluded((x) => (x.includes(id) ? x.filter((y) => y !== id) : [...x, id]));

  return (
    <section className="bg-white rounded-2xl shadow p-6 space-y-5">
      <header className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold">Proposed plan <span className="text-sm font-normal text-slate-500">· revision {p.revision}</span></h2>
          <p className="text-slate-600 text-sm mt-1">{p.rationale}</p>
        </div>
        <span className={`px-3 py-1 rounded-full text-sm font-medium ${p.within_budget ? "bg-emerald-100 text-emerald-700" : "bg-red-100 text-red-700"}`}>
          {p.within_budget ? "Within budget" : "Over budget / gaps"}
        </span>
      </header>

      <div>
        <div className="flex justify-between text-sm mb-1"><span>{money(p.total_cost)}</span><span>Budget {money(p.budget)}</span></div>
        <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
          <div className={`h-full ${p.within_budget ? "bg-emerald-500" : "bg-red-500"}`} style={{ width: `${pct}%` }} />
        </div>
      </div>

      <div className="grid gap-3 md:grid-cols-2">
        {p.selection.map((v) => (
          <div key={v.id} className={`border rounded-xl p-4 ${excluded.includes(v.id) ? "opacity-50 border-red-300" : "border-slate-200"}`}>
            <div className="flex justify-between text-xs uppercase tracking-wide text-slate-500"><span>{v.category}</span><span>★ {v.rating}</span></div>
            <h4 className="font-semibold mt-1">{v.name}</h4>
            <p className="text-sm text-slate-600">{v.description}</p>
            <div className="flex justify-between items-center mt-3">
              <span className="font-semibold">{money(v.cost)}</span>
              <button onClick={() => toggleEx(v.id)} className="text-xs text-red-600 hover:underline">
                {excluded.includes(v.id) ? "Keep" : "Exclude & find another"}
              </button>
            </div>
          </div>
        ))}
      </div>

      {p.notes.length > 0 && (
        <ul className="text-sm bg-amber-50 border border-amber-200 rounded-lg p-3 list-disc list-inside text-amber-900">
          {p.notes.map((n, i) => <li key={i}>{n}</li>)}
        </ul>
      )}

      <footer className="flex flex-wrap items-end gap-3 border-t pt-4">
        <label className="text-sm font-medium grid gap-1">New budget
          <input type="number" value={budget} onChange={(e) => setBudget(+e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 w-36" />
        </label>
        <button disabled={busy} onClick={() => onDecision({ decision: "revise", new_budget: budget, excluded_vendor_ids: excluded })}
          className="bg-slate-800 text-white rounded-lg px-4 py-2 disabled:opacity-60">Revise</button>
        <button disabled={busy} onClick={() => onDecision({ decision: "approve" })}
          className="bg-emerald-600 text-white rounded-lg px-4 py-2 disabled:opacity-60">Approve plan</button>
        <button disabled={busy} onClick={() => onDecision({ decision: "reject" })}
          className="text-red-600 px-3 py-2 disabled:opacity-60">Reject</button>
      </footer>
    </section>
  );
}
