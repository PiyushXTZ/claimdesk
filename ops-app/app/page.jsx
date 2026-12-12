"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, setSession } from "@/lib/api";

export default function OpsLogin() {
  const router = useRouter();
  const [email, setEmail] = useState("ops@suredrive.in");
  const [password, setPassword] = useState("ops123");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const session = await api("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      if (session.role !== "ops") throw new Error("Ops credentials required for this desk.");
      setSession(session);
      router.push("/queue");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-sm py-16">
      <h1 className="mb-1 text-2xl font-bold">Claims Ops Desk</h1>
      <p className="mb-6 text-sm text-slate-500">Hundreds of claims. One queue that sorts itself.</p>
      <form onSubmit={submit} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <label className="mb-1 block text-sm font-medium">Email</label>
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)}
          className="mb-4 w-full rounded-xl border border-slate-300 px-3 py-2.5 outline-none focus:border-indigo-500" required />
        <label className="mb-1 block text-sm font-medium">Password</label>
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)}
          className="mb-4 w-full rounded-xl border border-slate-300 px-3 py-2.5 outline-none focus:border-indigo-500" required />
        {error && <p className="mb-3 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</p>}
        <button type="submit" disabled={busy}
          className="w-full rounded-xl bg-indigo-600 py-3 font-semibold text-white hover:bg-indigo-700 disabled:opacity-50">
          {busy ? "Signing in…" : "Enter the desk"}
        </button>
      </form>
    </div>
  );
}
