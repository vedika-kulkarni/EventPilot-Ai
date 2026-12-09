import { money } from "../api";

export default function FinalPlan({ plan }) {
  const f = plan.final_plan;
  return (
    <section className="bg-white rounded-2xl shadow p-6 space-y-6">
      <div>
        <span className="px-3 py-1 rounded-full text-sm bg-emerald-100 text-emerald-700 font-medium">Approved</span>
        <h2 className="text-2xl font-bold mt-3">Your event plan</h2>
        <p className="text-slate-600 mt-1">{f.summary}</p>
      </div>
      <div className="grid md:grid-cols-2 gap-6">
        <div>
          <h3 className="font-semibold mb-2">Itinerary</h3>
          <ol className="border-l-2 border-indigo-200 pl-4 space-y-3">
            {f.itinerary.map((r, i) => (
              <li key={i}><span className="font-mono text-indigo-600 mr-2">{r.time}</span>{r.activity}</li>
            ))}
          </ol>
        </div>
        <div>
          <h3 className="font-semibold mb-2">Vendors</h3>
          <ul className="divide-y">
            {f.vendors.map((v) => (
              <li key={v.id} className="py-2 flex justify-between text-sm">
                <span><span className="capitalize text-slate-500">{v.category}</span> · {v.name}</span>
                <span className="font-medium">{money(v.cost)}</span>
              </li>
            ))}
            <li className="py-2 flex justify-between font-bold"><span>Total</span><span>{money(f.total_cost)} / {money(f.budget)}</span></li>
          </ul>
        </div>
      </div>
    </section>
  );
}
