import { useState } from "react";

const SERVICES = ["venue", "catering", "entertainment", "decor"];
const input = "w-full rounded-lg border border-slate-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-500";

export default function EventForm({ meta, onSubmit, loading }) {
  const [f, setF] = useState({
    event_type: "wedding", guests: 100, budget: 15000, city: "", date: "",
    start_time: "18:00", preferences: "", services: [...SERVICES],
  });
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const toggle = (s) =>
    setF({ ...f, services: f.services.includes(s) ? f.services.filter((x) => x !== s) : [...f.services, s] });

  const submit = (e) => {
    e.preventDefault();
    onSubmit({ ...f, city: f.city || meta.cities[0], guests: +f.guests, budget: +f.budget, date: f.date || null });
  };

  return (
    <form onSubmit={submit} className="bg-white rounded-2xl shadow p-6 grid gap-4 md:grid-cols-2">
      <label className="grid gap-1 text-sm font-medium">Event type
        <select className={input} value={f.event_type} onChange={set("event_type")}>
          {meta.event_types.map((t) => <option key={t}>{t}</option>)}
        </select>
      </label>
      <label className="grid gap-1 text-sm font-medium">City
        <select className={input} value={f.city || meta.cities[0]} onChange={set("city")}>
          {meta.cities.map((c) => <option key={c}>{c}</option>)}
        </select>
      </label>
      <label className="grid gap-1 text-sm font-medium">Guests
        <input type="number" min="1" className={input} value={f.guests} onChange={set("guests")} required />
      </label>
      <label className="grid gap-1 text-sm font-medium">Budget (USD)
        <input type="number" min="1" className={input} value={f.budget} onChange={set("budget")} required />
      </label>
      <label className="grid gap-1 text-sm font-medium">Date
        <input type="date" className={input} value={f.date} onChange={set("date")} />
      </label>
      <label className="grid gap-1 text-sm font-medium">Start time
        <input type="time" className={input} value={f.start_time} onChange={set("start_time")} />
      </label>
      <label className="grid gap-1 text-sm font-medium md:col-span-2">Preferences
        <textarea rows="3" className={input} value={f.preferences} onChange={set("preferences")}
          placeholder="e.g. romantic garden vibe, vegetarian menu, live jazz band, lots of flowers" />
      </label>
      <div className="md:col-span-2 flex flex-wrap gap-3">
        {SERVICES.map((s) => (
          <label key={s} className="flex items-center gap-2 capitalize text-sm">
            <input type="checkbox" checked={f.services.includes(s)} onChange={() => toggle(s)} /> {s}
          </label>
        ))}
      </div>
      <button disabled={loading}
        className="md:col-span-2 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white font-semibold rounded-lg py-3">
        {loading ? "Agents are working…" : "Plan my event"}
      </button>
    </form>
  );
}
