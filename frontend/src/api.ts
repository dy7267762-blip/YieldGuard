import { useState, useEffect } from "react";

export type Session = {
  access_token: string;
  user: { username: string; role: "engineer" | "manager" };
};
export type Feature = {
  sensor: string;
  score: number | null;
  rank: number | null;
  pass_mean: number | null;
  fail_mean: number | null;
  pass_n: number;
  fail_n: number;
  missing_pct: number;
  constant: boolean;
  outliers: number;
  excluded: string;
};
export type Page<T> = { items: T[]; total: number };
export type Investigation = {
  id: number;
  title: string;
  status: string;
  sensor: string;
  created_at: string;
  evidence: Feature;
};
export type CaseDetail = Investigation & {
  report: null | {
    sections: Record<string, string>;
    revision: number;
    sources: string[];
  };
  audit: {
    username: string;
    note: string;
    action: string;
    created_at: string;
  }[];
  runs: {
    id: number;
    trace: {
      tool?: string;
      error?: string;
      inputs: unknown;
      output: unknown;
    }[];
    recommendation: string;
  }[];
};
export type Summary = {
  daily: { day: string; passed: number; total: number }[];
  checks: { name: string; ok: boolean; detail: string }[];
  sensors: number;
  constants: number;
  incomplete: number;
  ranked: number;
};

export const session = (): Session | null =>
  JSON.parse(sessionStorage.getItem("session") || "null");
export function logout() {
  sessionStorage.removeItem("session");
  location.replace("/login");
}

export async function api<T>(
  path: string,
  body?: unknown,
  method = body ? "POST" : "GET",
): Promise<T> {
  const headers = new Headers();
  const token = session()?.access_token;
  if (token) headers.set("Authorization", "Bearer " + token);
  const form = body instanceof URLSearchParams;
  if (body && !form) headers.set("Content-Type", "application/json");
  const res = await fetch(import.meta.env.VITE_API_URL + path, {
    method,
    headers,
    body: form ? body : JSON.stringify(body),
  });
  if (res.status === 401 && path !== "/token") logout();
  if (!res.ok)
    throw Error(
      (await res.json().catch(() => null))?.error ||
        "Service unavailable. Please try again.",
    );
  return res.json();
}
export function useData<T>(path: string) {
  const [data, set] = useState<T>();
  const [error, fail] = useState("");
  const [revision, bump] = useState(0);
  useEffect(() => {
    let active = true;
    set(undefined);
    fail("");
    api<T>(path)
      .then((v) => {
        if (active) set(v);
      })
      .catch((e) => {
        if (active) fail(e.message);
      });
    return () => {
      active = false;
    };
  }, [path, revision]);
  return { data, error, reload: () => bump((i) => i + 1) };
}
