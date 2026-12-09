import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import { Toaster } from "sonner";
import Landing from "./pages/Landing";
import PlanView from "./pages/PlanView";
import Invite from "./pages/Invite";
import MyPlans from "./pages/MyPlans";

function Nav() {
  return (
    <nav className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5">
      <Link to="/" className="font-display text-2xl font-extrabold tracking-tight">
        Festa<span className="text-rani">.</span>
      </Link>
      <Link to="/plans" className="text-sm font-medium text-ink-soft hover:text-ink">
        My events
      </Link>
    </nav>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/invite/:id" element={<Invite />} />
        <Route
          path="*"
          element={
            <>
              <Nav />
              <main className="mx-auto max-w-6xl px-5 pb-24">
                <Routes>
                  <Route path="/" element={<Landing />} />
                  <Route path="/plans" element={<MyPlans />} />
                  <Route path="/plan/:id" element={<PlanView />} />
                  <Route path="*" element={<p className="py-20 text-ink-soft">That page doesn't exist. <Link className="underline" to="/">Plan an event</Link></p>} />
                </Routes>
              </main>
            </>
          }
        />
      </Routes>
      <Toaster position="top-center" richColors />
    </BrowserRouter>
  );
}
