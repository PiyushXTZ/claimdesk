"use client";

import { useEffect, useRef, useState } from "react";

export function getToken() {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("cd_ops_token");
}

export function setSession({ token, role, name }) {
  localStorage.setItem("cd_ops_token", token);
  localStorage.setItem("cd_ops_name", name);
  localStorage.setItem("cd_ops_role", role);
}

export function clearSession() {
  ["cd_ops_token", "cd_ops_name", "cd_ops_role"].forEach((k) => localStorage.removeItem(k));
}

export async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

export function usePolling(fn, ms = 4000) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const fnRef = useRef(fn);
  fnRef.current = fn;

  useEffect(() => {
    let alive = true;
    const tick = async () => {
      try {
        const result = await fnRef.current();
        if (alive) { setData(result); setError(null); }
      } catch (e) {
        if (alive) setError(e.message);
      }
    };
    tick();
    const id = setInterval(tick, ms);
    return () => { alive = false; clearInterval(id); };
  }, [ms]);

  return { data, error };
}

export function useAuth() {
  useEffect(() => {
    if (!getToken()) window.location.replace("/");
  }, []);
}
