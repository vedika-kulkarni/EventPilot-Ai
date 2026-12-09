import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import * as Tabs from "@radix-ui/react-tabs";
import { motion } from "framer-motion";
import { toast } from "sonner";
import { CalendarPlus, CloudRain, Copy, FileText, Wand2 } from "lucide-react";
import { decide, errorMessage, exportUrl, getPlan } from "../lib/api";
import { cn, hostKey, inr, inrFull, prettyDate } from "../lib/utils";

const tab = "px-4 py-2 text-sm font-semibold text-ink-soft border-b-2 border-transparent data-[state=active]:border-rani data-[state=active]:text-ink";
const card = "rounded-xl border border-line bg-white p-5";

function Banner({ plan, onDecide, busy }) {
  const key = hostKey(plan.id);
  if (plan.status === "needs_approval")
    return (
      <div className="rounded-xl border-2 border-marigold bg-marigold-wash p-5">
        <h2 className="text-xl font-bold">This plan needs your approval</h2>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
          {plan.compliance.violations.map((v) => <li key={v}>{v}</li>)}
        </ul>
        {key ? (
          <div className="mt-4 flex gap-3">
            <button disabled={busy} onClick={() => onDecide("approve")} className="rounded-lg bg-ink px-5 py-2.5 font-semibold text-white hover:bg-mehendi disabled:opacity-50">Approve and book</button>
            <button disabled={busy} onClick={() => onDecide("decline")} className="rounded-lg border border-ink/30 px-5 py-2.5 font-semibold hover:bg-white disabled:opacity-50">Decline</button>
          </div>
        ) : (
          <p className="mt-3 text-sm">Only the host can approve this plan, from the browser that created it.</p>
        )}
      </div>
    );
  const tone = { booked: "bg-mehendi-wash text-mehendi", declined: "bg-paper text-ink-soft border border-line", rejected: "bg-rani-wash text-rani", refused: "bg-rani-wash text-rani" }[plan.status];
  const text = { booked: "Approved and booked.", declined: "You declined this plan. Nothing was booked." }[plan.status] || plan.final_message;
  return <div className={cn("rounded-xl p-4 text-sm font-medium", tone)}>{text}</div>;
}

function Budget({ plan }) {
  const { total_cost_inr: total, budget_breakdown: lines } = plan.plan;
  const budget = plan.requirements.budget_inr;
  return (
    <div className={card}>
      <div className="flex items-baseline justify-between">
        <h3 className="text-lg font-bold">Budget</h3>
        <span className={cn("text-sm font-semibold", total > budget ? "text-rani" : "text-mehendi")}>
          {inrFull(total)} of {inrFull(budget)}
        </span>
      </div>
      <ul className="mt-4 space-y-3">
        {lines.map((l) => (
          <li key={l.category}>
            <div className="flex justify-between text-sm"><span className="capitalize">{l.category}: <span className="text-ink-soft">{l.vendor}</span></span><span>{inrFull(l.amount_inr)}</span></div>
            <div className="mt-1 h-1.5 rounded-full bg-paper"><div className="h-full rounded-full bg-marigold" style={{ width: `${Math.max(3, (l.amount_inr / total) * 100)}%` }} /></div>
          </li>
        ))}
      </ul>
    </div>
  );
}

function PlanTab({ plan }) {
  const { insights: ins, shortlist, requirements: req } = plan;
  return (
    <div className="grid gap-5 lg:grid-cols-[1.4fr_1fr]">
      <div className="space-y-5">
        <p className="text-lg leading-relaxed">{plan.plan.summary}</p>
        {plan.optimization_log?.length > 0 && (
          <div className="rounded-xl bg-mehendi-wash p-4 text-sm">
            <p className="flex items-center gap-2 font-semibold text-mehendi"><Wand2 size={16} /> The planner cut costs for you</p>
            <ul className="mt-2 list-disc pl-5">{plan.optimization_log.map((o) => <li key={o}>{o}</li>)}</ul>
          </div>
        )}
        <div className={card}>
          <h3 className="text-lg font-bold">Vendors</h3>
          <ul className="mt-3 divide-y divide-line">
            {Object.entries(shortlist).map(([cat, v]) => (
              <li key={cat} className="py-3">
                <p className="font-semibold">{v.name} <span className="font-normal capitalize text-ink-faint">({cat})</span></p>
                <p className="text-sm text-ink-soft">{v.reason}</p>
              </li>
            ))}
          </ul>
        </div>
        <div className={card}>
          <h3 className="text-lg font-bold">Run of show</h3>
          <ol className="mt-3 space-y-2">
            {plan.plan.timeline.map((t, i) => (
              <li key={i} className="grid grid-cols-[5rem_1fr] gap-3 text-sm"><span className="font-semibold">{t.time}</span><span>{t.activity}</span></li>
            ))}
          </ol>
        </div>
      </div>
      <div className="space-y-5">
        <Budget plan={plan} />
        <div className={card}>
          <div className="flex items-end justify-between">
            <h3 className="text-lg font-bold">Plan health</h3>
            <span className="font-display text-3xl font-extrabold">{ins.health.score}<span className="text-base text-ink-faint">/100</span></span>
          </div>
          <ul className="mt-3 space-y-2 text-sm">
            {ins.health.factors.map((f) => (
              <li key={f.name}><div className="flex justify-between"><span>{f.name}</span><span className="text-ink-soft">{f.score}/{f.max}</span></div><p className="text-ink-faint">{f.note}</p></li>
            ))}
          </ul>
        </div>
        <div className={card}>
          <h3 className="flex items-center gap-2 text-lg font-bold"><CloudRain size={18} /> Weather on {ins.weather.month || "the day"}</h3>
          <p className="mt-2 text-sm text-ink-soft">{ins.weather.advice}</p>
        </div>
        {ins.packages.length > 0 && (
          <div className={card}>
            <h3 className="text-lg font-bold">Other ways to do it</h3>
            <p className="text-sm text-ink-soft">The same event for {req.guest_count} guests, three price points.</p>
            <ul className="mt-3 space-y-2">
              {ins.packages.map((p) => (
                <li key={p.tier} className="flex items-center justify-between rounded-lg bg-paper p-3 text-sm">
                  <span><span className="font-semibold">{p.label}</span> <span className="text-ink-faint">{inr(p.per_guest_inr)} a guest</span></span>
                  <span className={p.fits_budget ? "font-semibold text-mehendi" : "text-rani"}>{inr(p.total_cost_inr)}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}

function Countdown({ plan }) {
  const items = plan.insights.checklist;
  if (!items.length) return <p className="text-ink-soft">Add a date to get a countdown.</p>;
  return (
    <ul className="max-w-xl divide-y divide-line rounded-xl border border-line bg-white">
      {items.map((c) => (
        <li key={c.task} className="flex items-start justify-between gap-4 p-4 text-sm">
          <span>{c.task}</span>
          <span className={cn("shrink-0 font-medium", c.urgent ? "text-rani" : "text-ink-soft")}>{c.urgent ? "Overdue, " : ""}{prettyDate(c.due).replace(/^\w+, /, "")}</span>
        </li>
      ))}
    </ul>
  );
}

function Guests({ plan }) {
  const s = plan.rsvp_summary;
  const link = `${window.location.origin}/invite/${plan.id}`;
  if (plan.status !== "booked") return <p className="text-ink-soft">The invite link opens once the plan is approved and booked.</p>;
  const copy = () => navigator.clipboard.writeText(link).then(() => toast.success("Invite link copied"));
  return (
    <div className="max-w-xl space-y-5">
      <div className={card}>
        <h3 className="text-lg font-bold">Invite link</h3>
        <div className="mt-3 flex gap-2">
          <input readOnly value={link} className="min-w-0 flex-1 rounded-lg border border-line bg-paper px-3 py-2 text-sm" aria-label="Invite link" />
          <button onClick={copy} className="flex items-center gap-2 rounded-lg bg-ink px-4 py-2 text-sm font-semibold text-white hover:bg-rani"><Copy size={15} /> Copy link</button>
        </div>
      </div>
      <div className={card}>
        <h3 className="text-lg font-bold">Headcount</h3>
        <p className="mt-2 font-display text-4xl font-extrabold">{s.attending}<span className="text-lg text-ink-faint"> of {s.expected} expected</span></p>
        <p className="mt-2 text-sm text-ink-soft">{s.responses} replies, {s.declined} declined. For the caterer: {s.veg} vegetarian, {s.non_veg} non-vegetarian.</p>
      </div>
    </div>
  );
}

export default function PlanView() {
  const { id } = useParams();
  const [plan, setPlan] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => getPlan(id).then(setPlan).catch((e) => setError(errorMessage(e))), [id]);
  useEffect(() => { load(); }, [load]);

  async function onDecide(d) {
    setBusy(true);
    try { setPlan(await decide(id, d, hostKey(id))); toast.success(d === "approve" ? "Booked" : "Plan declined"); }
    catch (e) { toast.error(errorMessage(e)); }
    setBusy(false);
  }

  if (error) return <p className="py-20 text-ink-soft">{error} <Link className="underline" to="/">Plan a new event</Link></p>;
  if (!plan) return <p className="py-20 text-ink-soft">Loading your plan…</p>;
  const req = plan.requirements, hasPlan = !!plan.plan;

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-6 pt-4">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-4xl font-extrabold capitalize sm:text-5xl">{req ? `${req.event_type} in ${req.city}` : "Your event"}</h1>
          {hasPlan && <p className="mt-2 text-ink-soft">{prettyDate(plan.insights.event_date_iso)} · {req.guest_count} guests</p>}
        </div>
        {hasPlan && (
          <div className="no-print flex gap-2 text-sm font-medium">
            <a href={exportUrl(id, "export.ics")} className="flex items-center gap-2 rounded-lg border border-line bg-white px-3 py-2 hover:border-rani"><CalendarPlus size={16} /> Add to calendar</a>
            <a href={exportUrl(id, "export.md")} className="flex items-center gap-2 rounded-lg border border-line bg-white px-3 py-2 hover:border-rani"><FileText size={16} /> Download plan</a>
          </div>
        )}
      </header>
      <Banner plan={plan} onDecide={onDecide} busy={busy} />
      {hasPlan ? (
        <Tabs.Root defaultValue="plan">
          <Tabs.List className="mb-6 flex border-b border-line">
            <Tabs.Trigger value="plan" className={tab}>Plan</Tabs.Trigger>
            <Tabs.Trigger value="countdown" className={tab}>Countdown</Tabs.Trigger>
            <Tabs.Trigger value="guests" className={tab}>Guests</Tabs.Trigger>
          </Tabs.List>
          <Tabs.Content value="plan"><PlanTab plan={plan} /></Tabs.Content>
          <Tabs.Content value="countdown"><Countdown plan={plan} /></Tabs.Content>
          <Tabs.Content value="guests"><Guests plan={plan} /></Tabs.Content>
        </Tabs.Root>
      ) : (
        <Link to="/" className="inline-block rounded-lg bg-ink px-5 py-2.5 font-semibold text-white hover:bg-rani">Try a different request</Link>
      )}
    </motion.div>
  );
}
