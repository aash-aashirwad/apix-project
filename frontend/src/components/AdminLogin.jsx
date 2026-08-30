import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { endpoints } from "../lib/api";

export default function AdminLogin({ onAuthChange }) {
  const [open, setOpen] = useState(false);
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [loggedInAs, setLoggedInAs] = useState(
    localStorage.getItem("apix_admin_user") || null
  );
  const [triggerStatus, setTriggerStatus] = useState("");

  async function handleLogin(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await endpoints.login(username, password);
      localStorage.setItem("apix_admin_token", res.data.access_token);
      localStorage.setItem("apix_admin_user", username);
      setLoggedInAs(username);
      onAuthChange?.(true);
      setOpen(false);
    } catch (err) {
      setError(
        err.response?.status === 401
          ? "Incorrect username or password."
          : "Could not reach the backend — is it running?"
      );
    } finally {
      setLoading(false);
    }
  }

  function handleLogout() {
    localStorage.removeItem("apix_admin_token");
    localStorage.removeItem("apix_admin_user");
    setLoggedInAs(null);
    onAuthChange?.(false);
  }

  async function handleTrigger() {
    setTriggerStatus("Running…");
    try {
      const res = await endpoints.triggerCollection();
      setTriggerStatus(`Done — triggered by ${res.data.triggered_by}`);
    } catch (err) {
      setTriggerStatus(err.response?.status === 401 ? "Session expired — log in again." : "Failed.");
    }
  }

  if (loggedInAs) {
    return (
      <div className="flex items-center gap-2 flex-wrap">
        <span className="text-[11px] px-2.5 py-1.5 rounded-full border border-border text-text-dim">
          Admin: <b className="text-text">{loggedInAs}</b>
        </span>
        <button onClick={handleTrigger}
          className="text-[11px] px-2.5 py-1.5 rounded-full border border-amber text-amber hover:bg-amber-dim transition-colors">
          Run collection now
        </button>
        <button onClick={handleLogout}
          className="text-[11px] px-2.5 py-1.5 rounded-full border border-border text-text-mute hover:text-signal-red hover:border-signal-red transition-colors">
          Log out
        </button>
        {triggerStatus && <span className="text-[11px] text-text-mute mono">{triggerStatus}</span>}
      </div>
    );
  }

  return (
    <div className="relative">
      <button
        onClick={() => setOpen(!open)}
        className="text-[11px] px-2.5 py-1.5 rounded-full border border-border text-text-dim hover:border-amber hover:text-amber transition-colors"
      >
        Admin login
      </button>
      <AnimatePresence>
        {open && (
          <motion.form
            initial={{ opacity: 0, y: -8, scale: 0.97 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -8, scale: 0.97 }}
            transition={{ duration: 0.18 }}
            onSubmit={handleLogin}
            className="absolute right-0 top-full mt-2 w-64 bg-panel border border-border rounded-xl p-4 z-50 shadow-xl"
          >
            <div className="text-xs text-text-mute mb-3">Sign in to trigger a manual collection run or provision institutional API keys.</div>
            <input
              value={username} onChange={(e) => setUsername(e.target.value)}
              placeholder="Username"
              className="w-full mb-2 px-3 py-2 rounded-lg bg-navy-0 border border-border text-sm text-text placeholder-text-mute focus:outline-none focus:border-amber"
            />
            <input
              type="password" value={password} onChange={(e) => setPassword(e.target.value)}
              placeholder="Password"
              className="w-full mb-3 px-3 py-2 rounded-lg bg-navy-0 border border-border text-sm text-text placeholder-text-mute focus:outline-none focus:border-amber"
            />
            {error && <div className="text-[11.5px] text-signal-red mb-2">{error}</div>}
            <button
              type="submit" disabled={loading}
              className="w-full py-2 rounded-lg bg-amber text-navy-0 text-sm font-semibold hover:opacity-90 transition-opacity disabled:opacity-50"
            >
              {loading ? "Signing in…" : "Sign in"}
            </button>
          </motion.form>
        )}
      </AnimatePresence>
    </div>
  );
}
