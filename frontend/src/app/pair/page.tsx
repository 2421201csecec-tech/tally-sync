"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import AuthForm from "../components/AuthForm";
import Header from "../components/Header";
import { api } from "@/lib/api";

type Device = {
  code: string;
  hostname: string;
  merchant: string;
  status: "pending" | "approved" | "connected" | "denied" | "expired";
  expires_in: number;
};

export default function PairPage() {
  return <Suspense fallback={<p>Opening connection…</p>}><PairContent /></Suspense>;
}

function PairContent() {
  const params = useSearchParams();
  const router = useRouter();
  const code = params.get("code") || "";
  return <Connection key={code} code={code} navigate={(value) =>
    router.replace(value ? `/pair?code=${encodeURIComponent(value)}` : "/pair")} />;
}

function Connection({ code, navigate }: { code: string; navigate: (value: string) => void }) {
  const router = useRouter();
  const [csrf, setCsrf] = useState<string | null>(null);
  const [signup, setSignup] = useState(false);
  const [device, setDevice] = useState<Device>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    let active = true;
    async function open() {
      const session = await api<{ authenticated: boolean; csrf: string }>("/auth/me");
      if (!active) return;
      setCsrf(session.authenticated ? session.csrf : "");
      if (!session.authenticated || !code) return;
      const result = await api<Device>(`/pair?code=${encodeURIComponent(code)}`, { cache: "no-store" });
      if (active) {
        setSeconds(result.expires_in);
        setDevice(result);
      }
    }
    open().catch(e => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [code]);

  useEffect(() => {
    if (device?.status !== "pending") return;
    const end = Date.now() + device.expires_in * 1000;
    const timer = setInterval(() => setSeconds(Math.max(0, Math.ceil((end - Date.now()) / 1000))), 1000);
    return () => clearInterval(timer);
  }, [device]);

  useEffect(() => {
    if (device?.status !== "approved") return;
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    const end = Date.now() + 60000;
    async function check() {
      try {
        const result = await api<Device>(`/pair?code=${encodeURIComponent(code)}`, { cache: "no-store" });
        if (!active) return;
        setError("");
        if (result.status !== "approved") {
          setDevice(result);
          return;
        }
      } catch {
        if (!active) return;
        setError("Couldn’t reach the server. Retrying…");
      }
      if (Date.now() < end) timer = setTimeout(check, 2000);
      else setError("No confirmation yet. Check that the agent is running, then retry.");
    }
    timer = setTimeout(check, 1000);
    return () => { active = false; clearTimeout(timer); };
  }, [code, device]);

  async function decide(action: "allow" | "deny") {
    if (!device || busy) return;
    setBusy(true);
    setError("");
    try {
      await api("/pair/decision", { method: "POST", body: JSON.stringify({ code: device.code, action, csrf }) });
      setDevice({ ...device, status: action === "allow" ? "approved" : "denied" });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn’t confirm your choice.");
    } finally { setBusy(false); }
  }

  const expired = device?.status === "expired" || (device?.status === "pending" && !seconds);
  return <>
    {csrf ? <Header authenticated csrf={csrf} /> : <header className="topbar"><span className="brand">TALLY SYNC</span></header>}
    <main className="auth card" aria-live="polite">
      {error && <><p className="error" role="alert">{error}</p>
        <button className="secondary" onClick={() => location.reload()}>Retry</button></>}
      {csrf === null ? !error && <p>Checking your account…</p> :
       !csrf ? <>
        <h1>{signup ? "Create an account" : "Log in to connect"}</h1>
        <p>After signing in, you can review the PC before connecting.</p>
        <AuthForm key={String(signup)} signup={signup} onSuccess={() => location.reload()} />
        <p><button className="secondary" onClick={() => setSignup(!signup)}>
          {signup ? "Log in instead" : "Create an account"}</button></p>
      </> : !device ? code && !error ? <p>Checking the code…</p> :
        <form className="form" onSubmit={e => {
          e.preventDefault();
          navigate(String(new FormData(e.currentTarget).get("code")).trim());
        }}>
          <h1>Connect a PC</h1>
          <label htmlFor="code">Enter the code from the Tally Sync tray menu.</label>
          <input id="code" name="code" placeholder="ABCD-2345" autoComplete="one-time-code" required />
          <button>Check code</button>
        </form> : expired ? <>
          <h1>Connection expired</h1>
          <p>Choose “Get a new code” in the Tally Sync tray menu or restart the agent.</p>
          <button onClick={() => navigate("")}>Enter another code</button>
        </> : device.status === "pending" ? <>
          <h1>Connect {device.hostname}?</h1>
          <p>Compare this code with the Tally Sync tray menu on your PC before connecting to <strong>{device.merchant}</strong>.</p>
          <span className="code">{device.code}</span>
          <p className="muted" aria-live="off">Expires in {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, "0")}</p>
          <p>You’ll choose which Tally companies to sync next.</p>
          <div className="actions">
            <button disabled={busy} onClick={() => decide("allow")}>Connect PC</button>
            <button disabled={busy} className="secondary" onClick={() => decide("deny")}>Deny</button>
          </div>
        </> : device.status === "approved" ? <>
          <h1>Waiting for {device.hostname}</h1>
          <p>Approved. Keep the agent running while it confirms the connection.</p>
        </> : device.status === "connected" ? <>
          <h1>{device.hostname} is connected</h1>
          <p>Open your companies in Tally, then select them on the dashboard.</p>
          <button onClick={() => router.replace("/dashboard")}>Choose companies</button>
        </> : <>
          <h1>Connection denied</h1>
          <button onClick={() => navigate("")}>Enter another code</button>
        </>}
    </main>
  </>;
}
