"use client";

import { useEffect, useRef, useState } from "react";

/* API base is same-origin: next.config.js rewrites /api/* to the backend. */

export function getToken() {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("cd_token");
}

export function setSession({ token, role, name }) {
  localStorage.setItem("cd_token", token);
  localStorage.setItem("cd_role", role);
  localStorage.setItem("cd_name", name);
}

export function clearSession() {
  localStorage.removeItem("cd_token");
  localStorage.removeItem("cd_role");
  localStorage.removeItem("cd_name");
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

/** Poll any fetcher on an interval; returns { data, error, refresh }. */
export function usePolling(fn, ms = 5000) {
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

/** Guard a page: bounce to the login screen when no token is stored. */
export function useAuth() {
  useEffect(() => {
    if (!getToken()) window.location.replace("/");
  }, []);
}
