import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { toast } from "sonner";
import { CalendarPlus } from "lucide-react";
import { API, errorMessage, getInvite, sendRsvp } from "../lib/api";
import { prettyDate } from "../lib/utils";

/** Countdown to the event day, ticking every second. */
function useCountdown(iso) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(t); }, []);
  if (!iso) return null;
  const ms = new Date(iso + "T00:00:00").getTime() - now;
  if (ms <= 0) return "It's party time!";
  const s = Math.floor(ms / 1000);
  return `${Math.floor(s / 86400)}d ${Math.floor((s % 86400) / 3600)}h ${Math.floor((s % 3600) / 60)}m ${s % 60}s to go`;
}

export default function Invite() {
  const { id } = useParams();
  const [inv, setInv] = useState(null);
  const [error, setError] = useState("");
  const [form, setForm] = useState({ name: "", attending: true, plus_ones: 0, diet: "any" });
  const [sent, setSent] = useState(false);
  const countdown = useCountdown(inv?.date);

  useEffect(() => { getInvite(id).then(setInv).catch((e) => setError(errorMessage(e))); }, [id]);

  async function submit(e) {
    e.preventDefault();
    try { await sendRsvp(id, form); setSent(true); toast.success("Your reply is in"); }
    catch (err) { toast.error(errorMessage(err)); }
  }

  if (error) return <p className="p-10 text-ink-soft">{error}</p>;
  if (!inv) return <p className="p-10 text-ink-soft">Loading the invite…</p>;
  const field = "mt-1 w-full rounded-lg border border-line bg-paper px-3 py-2 outline-none focus:border-rani";

  return (
    <div className="mx-auto max-w-lg px-5 py-10">
      <div className="ticket">
        <div className="bg-ink p-8 text-white">
          <p className="text-sm text-white/70 capitalize">You're invited to a {inv.event_type}</p>
          <h1 className="mt-2 text-4xl font-extrabold">{inv.venue}</h1>
          <p className="mt-3">{prettyDate(inv.date)} · {inv.city}</p>
          <p className="mt-4 font-display text-xl font-bold text-marigold" aria-live="off">{countdown}</p>
        </div>
        <div className="p-8">
          <p className="text-ink-soft">{inv.summary}</p>
          <ol className="mt-4 space-y-1 text-sm">{inv.timeline.map((t, i) => <li key={i}><b>{t.time}</b> {t.activity}</li>)}</ol>
          <a href={`${API}/api/plans/${id}/invite.ics`} className="mt-4 inline-flex items-center gap-2 text-sm font-semibold text-rani"><CalendarPlus size={16} /> Add to calendar</a>
        </div>
        <div className="perforation" />
        {sent ? (
          <p className="p-8 font-medium">Thanks, {form.name}. Reply again any time to change your answer.</p>
        ) : (
          <form onSubmit={submit} className="space-y-4 p-8">
            <h2 className="text-xl font-bold">Will you come?</h2>
            <label className="block text-sm font-medium">Your name<input required maxLength={80} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className={field} /></label>
            <div className="flex gap-3">
              {[["Yes, I'll be there", true], ["Can't make it", false]].map(([label, v]) => (
                <button type="button" key={label} onClick={() => setForm({ ...form, attending: v })} aria-pressed={form.attending === v}
                  className={`flex-1 rounded-lg border px-3 py-2 text-sm font-semibold ${form.attending === v ? "border-ink bg-ink text-white" : "border-line"}`}>{label}</button>
              ))}
            </div>
            {form.attending && (
              <div className="grid grid-cols-2 gap-3">
                <label className="text-sm font-medium">Plus-ones<select value={form.plus_ones} onChange={(e) => setForm({ ...form, plus_ones: +e.target.value })} className={field}>{[0, 1, 2, 3, 4, 5].map((n) => <option key={n}>{n}</option>)}</select></label>
                <label className="text-sm font-medium">Food<select value={form.diet} onChange={(e) => setForm({ ...form, diet: e.target.value })} className={field}><option value="any">No preference</option><option value="veg">Vegetarian</option><option value="non-veg">Non-vegetarian</option></select></label>
              </div>
            )}
            <button className="w-full rounded-lg bg-rani py-3 font-semibold text-white hover:bg-ink">Send my reply</button>
            <p className="text-center text-xs text-ink-faint">{inv.rsvp_summary.attending} of {inv.rsvp_summary.expected} guests confirmed so far</p>
          </form>
        )}
      </div>
    </div>
  );
}
