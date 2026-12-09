import { Link } from "react-router-dom";
import { savedPlans } from "../lib/utils";

export default function MyPlans() {
  const plans = savedPlans();
  return (
    <section className="max-w-xl pt-10">
      <h1 className="text-4xl font-extrabold">My events</h1>
      {plans.length === 0 ? (
        <p className="mt-6 text-ink-soft">No events yet. <Link to="/" className="font-medium text-rani underline">Plan your first one</Link>. Events you create stay in this browser.</p>
      ) : (
        <ul className="mt-6 divide-y divide-line rounded-xl border border-line bg-white">
          {plans.map((p) => (
            <li key={p.id}>
              <Link to={`/plan/${p.id}`} className="flex items-center justify-between p-4 hover:bg-paper">
                <span className="font-medium capitalize">{p.title}</span>
                <span className="text-sm text-ink-faint">{new Date(p.at).toLocaleDateString("en-IN")}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
