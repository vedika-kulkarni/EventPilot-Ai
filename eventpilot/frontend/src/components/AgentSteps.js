import { AnimatePresence, motion } from "framer-motion";
import { Check, Loader2 } from "lucide-react";
import { cn } from "../lib/utils";

export const STEP_LABEL = {
  intake: "Reading your brief",
  venue: "Matching venue and vendors",
  planner: "Drafting the day and the budget",
  insights: "Checking weather and timing",
  compliance: "Reviewing against budget and policy",
  optimizer: "Trimming the cost",
  human_approval: "Waiting for your approval",
  finalize: "Booking",
  reject: "Closing the plan",
  declined: "Closing the plan",
};

/** Live list of what the planning team is doing. The last step spins until the next one arrives. */
export default function AgentSteps({ steps, running }) {
  return (
    <ol className="space-y-2" aria-live="polite">
      <AnimatePresence initial={false}>
        {steps.map((s, i) => {
          const active = running && i === steps.length - 1;
          return (
            <motion.li key={i} initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }}
              className="flex items-start gap-3 text-sm">
              <span className={cn("mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full",
                active ? "bg-marigold/30 text-marigold-deep" : "bg-mehendi text-white")}>
                {active ? <Loader2 size={12} className="animate-spin" /> : <Check size={12} />}
              </span>
              <span>
                <span className="font-medium">{STEP_LABEL[s.node] || s.node}</span>
                {s.log?.[0] && <span className="block text-ink-soft">{s.log[0].replace(/^\[[^\]]+\]\s*/, "")}</span>}
              </span>
            </motion.li>
          );
        })}
      </AnimatePresence>
    </ol>
  );
}
