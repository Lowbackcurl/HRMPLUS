"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { createBrowserClient } from "@supabase/ssr";

type Mode = "password" | "magic";

export default function LoginPage() {
  const [mode, setMode] = useState<Mode>("password");
  const [email, setEmail] = useState("admin@hrmplus.nl");
  const [password, setPassword] = useState("");
  const [sent, setSent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const router = useRouter();

  const supabase = createBrowserClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
  );

  async function handlePassword(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    const { error } = await supabase.auth.signInWithPassword({ email, password });
    if (error) {
      setError(error.message);
    } else {
      router.push("/dashboard");
      router.refresh();
    }
    setLoading(false);
  }

  async function handleOAuth(provider: "google" | "azure") {
    setLoading(true);
    setError("");
    const { error } = await supabase.auth.signInWithOAuth({
      provider,
      options: {
        redirectTo: `${window.location.origin}/auth/callback?next=/dashboard`,
        scopes: provider === "azure" ? "openid profile email" : undefined,
      },
    });
    if (error) { setError(error.message); setLoading(false); }
  }

  async function handleMagicLink(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: `${window.location.origin}/auth/callback?next=/dashboard` },
    });
    if (error) {
      setError(error.message);
    } else {
      setSent(true);
    }
    setLoading(false);
  }

  return (
    <div style={{
      minHeight: "100vh", background: "var(--plum)",
      display: "flex", alignItems: "center", justifyContent: "center",
    }}>
      <div style={{
        background: "var(--bg-sidebar)", borderRadius: 16,
        padding: "48px 40px", width: 380,
        border: "1px solid var(--border)",
      }}>
        {/* Logo */}
        <div style={{ marginBottom: 32, textAlign: "center" }}>
          <span style={{ fontFamily: "Syne, sans-serif", fontWeight: 800, fontSize: 32 }}>
            HRM<span style={{ color: "var(--orange)" }}>+</span>
          </span>
          <p style={{ fontSize: 11, color: "var(--text-secondary)", letterSpacing: "2px",
            textTransform: "uppercase", marginTop: 4 }}>people platform</p>
        </div>

        {sent ? (
          <div style={{ textAlign: "center" }}>
            <div style={{ fontSize: 40, marginBottom: 16 }}>📬</div>
            <p style={{ fontSize: 15, fontWeight: 600, marginBottom: 8 }}>Check je inbox</p>
            <p style={{ fontSize: 13, color: "var(--text-secondary)", lineHeight: 1.6 }}>
              We hebben een magic link gestuurd naar <strong>{email}</strong>.
              Klik op de link om in te loggen.
            </p>
            <button
              onClick={() => setSent(false)}
              style={{ marginTop: 16, fontSize: 12, color: "var(--orange)",
                background: "none", border: "none", cursor: "pointer" }}
            >
              ← Terug
            </button>
          </div>
        ) : (
          <>
            {/* Mode toggle */}
            <div style={{
              display: "flex", background: "rgba(255,255,255,0.06)",
              borderRadius: 8, padding: 3, marginBottom: 24,
            }}>
              {(["password", "magic"] as Mode[]).map((m) => (
                <button
                  key={m}
                  onClick={() => { setMode(m); setError(""); }}
                  style={{
                    flex: 1, padding: "7px 0", fontSize: 12, fontWeight: 500,
                    border: "none", borderRadius: 6, cursor: "pointer",
                    background: mode === m ? "var(--orange)" : "transparent",
                    color: mode === m ? "#fff" : "var(--text-secondary)",
                    transition: "all 0.15s",
                  }}
                >
                  {m === "password" ? "Wachtwoord" : "Magic link"}
                </button>
              ))}
            </div>

            <form onSubmit={mode === "password" ? handlePassword : handleMagicLink}>
              <label style={{ fontSize: 12, color: "var(--text-secondary)",
                display: "block", marginBottom: 6 }}>
                E-mailadres
              </label>
              <input
                className="hrm-input"
                type="email"
                required
                value={email}
                onChange={e => setEmail(e.target.value)}
                placeholder="naam@bedrijf.nl"
                style={{ width: "100%", marginBottom: 12, fontSize: 14, boxSizing: "border-box" }}
              />

              {mode === "password" && (
                <>
                  <label style={{ fontSize: 12, color: "var(--text-secondary)",
                    display: "block", marginBottom: 6 }}>
                    Wachtwoord
                  </label>
                  <input
                    className="hrm-input"
                    type="password"
                    required
                    value={password}
                    onChange={e => setPassword(e.target.value)}
                    placeholder="••••••••"
                    style={{ width: "100%", marginBottom: 16, fontSize: 14, boxSizing: "border-box" }}
                  />
                </>
              )}

              {mode === "magic" && (
                <p style={{ fontSize: 12, color: "var(--text-secondary)", marginBottom: 16 }}>
                  We sturen een eenmalige inloglink naar je e-mailadres.
                </p>
              )}

              {error && (
                <p style={{ fontSize: 12, color: "#F07840", marginBottom: 12 }}>{error}</p>
              )}

              <button
                type="submit"
                className="btn-primary"
                disabled={loading}
                style={{ width: "100%", justifyContent: "center", opacity: loading ? 0.7 : 1 }}
              >
                {loading
                  ? "Even geduld…"
                  : mode === "password"
                    ? "Inloggen →"
                    : "Magic link versturen →"}
              </button>
            </form>

            {/* OAuth divider */}
            <div style={{ display: "flex", alignItems: "center", gap: 10, margin: "20px 0 16px" }}>
              <div style={{ flex: 1, height: 1, background: "var(--border)" }} />
              <span style={{ fontSize: 11, color: "var(--text-tertiary)" }}>of</span>
              <div style={{ flex: 1, height: 1, background: "var(--border)" }} />
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              <button
                onClick={() => handleOAuth("google")}
                disabled={loading}
                style={{
                  display: "flex", alignItems: "center", justifyContent: "center", gap: 10,
                  width: "100%", padding: "10px 16px", borderRadius: 8,
                  background: "rgba(255,255,255,0.07)", border: "1px solid var(--border)",
                  color: "var(--text-primary)", fontSize: 13, fontWeight: 500,
                  cursor: "pointer", transition: "background 0.15s",
                }}
                onMouseEnter={e => (e.currentTarget.style.background = "rgba(255,255,255,0.12)")}
                onMouseLeave={e => (e.currentTarget.style.background = "rgba(255,255,255,0.07)")}
              >
                <svg width="16" height="16" viewBox="0 0 24 24">
                  <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                  <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                  <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
                  <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
                </svg>
                Doorgaan met Google
              </button>
              <button
                onClick={() => handleOAuth("azure")}
                disabled={loading}
                style={{
                  display: "flex", alignItems: "center", justifyContent: "center", gap: 10,
                  width: "100%", padding: "10px 16px", borderRadius: 8,
                  background: "rgba(255,255,255,0.07)", border: "1px solid var(--border)",
                  color: "var(--text-primary)", fontSize: 13, fontWeight: 500,
                  cursor: "pointer", transition: "background 0.15s",
                }}
                onMouseEnter={e => (e.currentTarget.style.background = "rgba(255,255,255,0.12)")}
                onMouseLeave={e => (e.currentTarget.style.background = "rgba(255,255,255,0.07)")}
              >
                <svg width="16" height="16" viewBox="0 0 23 23">
                  <path fill="#f35325" d="M1 1h10v10H1z"/>
                  <path fill="#81bc06" d="M12 1h10v10H12z"/>
                  <path fill="#05a6f0" d="M1 12h10v10H1z"/>
                  <path fill="#ffba08" d="M12 12h10v10H12z"/>
                </svg>
                Doorgaan met Microsoft
              </button>
            </div>

            {/* Dev hint */}
            <p style={{ fontSize: 11, color: "var(--text-tertiary)", textAlign: "center", marginTop: 20 }}>
              Demo: admin@hrmplus.nl · HRMplus2026!
            </p>
          </>
        )}
      </div>
    </div>
  );
}
