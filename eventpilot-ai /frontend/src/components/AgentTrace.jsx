const COLORS = {
  planner: "bg-violet-100 text-violet-700", venue: "bg-sky-100 text-sky-700", catering: "bg-amber-100 text-amber-700",
  experience: "bg-pink-100 text-pink-700", budget_optimizer: "bg-emerald-100 text-emerald-700",
  itinerary: "bg-indigo-100 text-indigo-700", human: "bg-slate-200 text-slate-700",
};

export default function AgentTrace({ trace }) {
  return (
    <aside className="bg-white rounded-2xl shadow p-5">
      <h3 className="font-semibold mb-3">Agent activity</h3>
      <ol className="space-y-3 max-h-[28rem] overflow-y-auto">
        {trace.map((t, i) => (
          <li key={i} className="text-sm">
            <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${COLORS[t.agent] || "bg-slate-100"}`}>{t.agent}</span>
            <p className="mt-1 text-slate-600">{t.message}</p>
          </li>
        ))}
      </ol>
    </aside>
  );
}
