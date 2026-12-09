import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Sparkles } from "lucide-react";
import AgentSteps from "../components/AgentSteps";
import { errorMessage, streamPlan } from "../lib/api";
import { rememberPlan } from "../lib/utils";

const EXAMPLES = [
  "Wedding in Bangalore for 150 guests, ₹8 lakh, on 18 March, outdoor, with photography",
  "40-person birthday on a Delhi rooftop, ₹3 lakh, vegetarian, with a DJ",
  "Corporate offsite for 300 in Hyderabad next month, budget ₹10 lakh",
];

export default function Landing() {
  const nav = useNavigate();
  const [text, setText] = useState("");
  const [steps, setSteps] = useState([]);
  const [running, setRunning] = useState(false);
  const ctl = useRef(null);

  async function submit(e) {
    e.preventDefault();
    if (running) return;
    setSteps([]);
    setRunning(true);
    ctl.current = new AbortController();
    try {
      const plan = await streamPlan(text, (s) => setSteps((p) => [...p, s]), ctl.current.signal);
      rememberPlan(plan);
      nav(`/plan/${plan.id}`);
    } catch (err) {
      if (err.name !== "AbortError") toast.error(errorMessage(err));
      setRunning(false);
    }
  }

  return (
    <div className="grid items-start gap-12 pt-8 lg:grid-cols-[1fr_1.05fr] lg:pt-14">
      <section>
        <h1 className="text-5xl font-extrabold leading-[1.02] sm:text-6xl">
          Say what you're planning. Approve the plan before anything is booked.
        </h1>
        <p className="mt-6 max-w-md text-lg text-ink-soft">
          Five agents pick the venue, price every vendor from a real catalog, check the monsoon, and fix the plan
          themselves if it runs over budget. You stay in charge of the final yes.
        </p>
        <ul className="mt-8 space-y-2 text-sm text-ink-soft">
          <li>Prices come from the vendor catalog, never from the model.</li>
          <li>Plans over ₹2 lakh, or over budget, wait for your approval.</li>
          <li>Share one link and guests RSVP with a food preference.</li>
        </ul>
      </section>

      <form onSubmit={submit} className="ticket relative">
        <div className="p-7 pb-6">
          <label htmlFor="req" className="font-display text-xl font-bold">Your event, in a sentence</label>
          <textarea id="req" value={text} onChange={(e) => setText(e.target.value)} rows={4} maxLength={2000}
            disabled={running} required minLength={8}
            placeholder="Wedding in Bangalore for 150 guests, ₹8 lakh, 18 March, outdoor"
            className="mt-3 w-full resize-none rounded-lg border border-line bg-paper p-3 text-base outline-none focus:border-rani disabled:opacity-60" />
          <div className="mt-3 flex flex-wrap gap-2">
            {EXAMPLES.map((ex) => (
              <button key={ex} type="button" disabled={running} onClick={() => setText(ex)}
                className="rounded-full border border-line px-3 py-1 text-left text-xs text-ink-soft hover:border-rani hover:text-ink disabled:opacity-50">
                {ex.split(",")[0]}
              </button>
            ))}
          </div>
        </div>
        <div className="perforation" style={{ marginTop: "0px" }} />
        <div className="p-7 pt-6">
          {steps.length === 0 && !running ? (
            <button type="submit" disabled={text.trim().length < 8}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-ink py-3.5 font-semibold text-white transition hover:bg-rani disabled:cursor-not-allowed disabled:opacity-40">
              <Sparkles size={18} /> Plan my event
            </button>
          ) : (
            <AgentSteps steps={steps} running={running} />
          )}
        </div>
      </form>
    </div>
  );
}
