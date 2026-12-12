"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, setSession } from "@/lib/api";

export default function Login() {
  const router = useRouter();
  const [email, setEmail] = useState("customer@suredrive.in");
  const [password, setPassword] = useState("customer123");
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
      if (session.role !== "customer") throw new Error("Use the customer login on this app.");
      setSession(session);
      router.push("/track");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="py-10">
      <div className="mb-8 text-center">
        <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-3xl bg-gradient-to-br from-indigo-500 to-emerald-500 text-3xl">🚗</div>
        <h1 className="text-2xl font-bold">Welcome to ClaimDesk</h1>
        <p className="mt-2 text-sm text-slate-600">
          File a claim in minutes, watch it move in real time.
        </p>
      </div>

      <form onSubmit={submit} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <label className="mb-1 block text-sm font-medium">Email</label>
        <input
          type="email" value={email} onChange={(e) => setEmail(e.target.value)}
          className="mb-4 w-full rounded-xl border border-slate-300 px-3 py-2.5 outline-none focus:border-indigo-500"
          required
        />
        <label className="mb-1 block text-sm font-medium">Password</label>
        <input
          type="password" value={password} onChange={(e) => setPassword(e.target.value)}
          className="mb-4 w-full rounded-xl border border-slate-300 px-3 py-2.5 outline-none focus:border-indigo-500"
          required
        />
        {error && <p className="mb-3 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</p>}
        <button
          type="submit" disabled={busy}
          className="w-full rounded-xl bg-indigo-600 py-3 font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          {busy ? "Signing in…" : "Sign in"}
        </button>
      </form>

      <p className="mt-4 text-center text-xs text-slate-500">
        Demo login is prefilled. Bad day? We&apos;ll make the claim part easy.
      </p>
    </div>
  );
}
