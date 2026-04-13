"use client";

import Link from "next/link";
import { CalendarDays, Receipt, MessageSquare, CheckCircle, Clock } from "lucide-react";

const LEAVE_BALANCES = [
  { type: "Jaarlijks verlof", code: "annual",   entitled: 25, used: 10, pending: 0 },
  { type: "Ziekteverlof",     code: "sick",      entitled: 10, used: 1,  pending: 0 },
  { type: "Bijzonder verlof", code: "special",   entitled: 5,  used: 0,  pending: 0 },
];

const RECENT_REQUESTS = [
  { type: "Verlof", desc: "Vakantie · 14–18 april",    status: "submitted", date: "9 apr" },
  { type: "Declaratie", desc: "Treinreis Utrecht",      status: "approved",  date: "8 apr" },
  { type: "Verlof", desc: "Doktersafspraak · 10 apr",  status: "approved",  date: "5 apr" },
];

const ONBOARDING_CHECKLIST = [
  { label: "Arbeidscontract ondertekend", done: true },
  { label: "Identiteitsbewijs aangeleverd", done: true },
  { label: "Bankgegevens ingevoerd", done: true },
  { label: "Laptop en toegang ingericht", done: true },
  { label: "Kennismaking met team gepland", done: true },
  { label: "Intro HR-gesprek", done: false },
  { label: "Personeelshandboek gelezen", done: false },
];

export default function EmployeeDashboard() {
  const today = new Date();
  const hour = today.getHours();
  const greeting = hour < 12 ? "Goedemorgen" : hour < 18 ? "Goedemiddag" : "Goedenavond";

  return (
    <div>
      {/* Header */}
      <div style={{ marginBottom: 28 }}>
        <h1 style={{ fontSize: 24, fontFamily: "Syne, sans-serif", marginBottom: 4 }}>
          {greeting}, Marieke 👋
        </h1>
        <p style={{ fontSize: 13, color: "var(--text-secondary)" }}>
          {today.toLocaleDateString("nl-NL", { weekday: "long", day: "numeric", month: "long" })}
        </p>
      </div>

      {/* Quick action cards */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 12, marginBottom: 24 }}>
        {[
          { href: "/me/leave",    icon: <CalendarDays size={20} />, label: "Verlof aanvragen",  color: "#1A7AE8", sub: "15 dagen resterend" },
          { href: "/me/expenses", icon: <Receipt size={20} />,      label: "Declaratie indienen", color: "#E8611A", sub: "€ 124 in behandeling" },
          { href: "/me/hera",     icon: <MessageSquare size={20} />, label: "Vraag aan HERA",   color: "#E81A6B", sub: "AI HR-assistent" },
        ].map(card => (
          <Link key={card.href} href={card.href} style={{ textDecoration: "none" }}>
            <div className="hrm-card" style={{ cursor: "pointer" }}>
              <div style={{
                width: 42, height: 42, borderRadius: 10,
                background: `${card.color}22`, color: card.color,
                display: "flex", alignItems: "center", justifyContent: "center",
                marginBottom: 12,
              }}>{card.icon}</div>
              <p style={{ fontSize: 14, fontWeight: 600, marginBottom: 3 }}>{card.label}</p>
              <p style={{ fontSize: 11, color: "var(--text-secondary)" }}>{card.sub}</p>
            </div>
          </Link>
        ))}
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1.4fr 1fr", gap: 16 }}>
        {/* Left column */}
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          {/* Leave balances */}
          <div className="hrm-card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
              <h3 style={{ fontSize: 14, fontFamily: "Syne, sans-serif" }}>Verlofbalans 2026</h3>
              <Link href="/me/leave" style={{ fontSize: 11, color: "var(--orange)", textDecoration: "none" }}>
                Verlof aanvragen →
              </Link>
            </div>
            {LEAVE_BALANCES.map(b => {
              const remaining = b.entitled - b.used - b.pending;
              const pct = (remaining / b.entitled) * 100;
              return (
                <div key={b.code} style={{ marginBottom: 14 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 5 }}>
                    <span style={{ fontSize: 12 }}>{b.type}</span>
                    <span style={{ fontSize: 12, fontFamily: "Syne, sans-serif", fontWeight: 700 }}>
                      <span style={{ color: pct > 50 ? "#1AE8A0" : pct > 20 ? "#E8C81A" : "#FF6B6B" }}>
                        {remaining}
                      </span>
                      <span style={{ color: "var(--text-tertiary)", fontWeight: 400 }}> / {b.entitled} dagen</span>
                    </span>
                  </div>
                  <div style={{ height: 5, background: "rgba(255,255,255,0.08)", borderRadius: 3 }}>
                    <div style={{
                      width: `${pct}%`, height: "100%", borderRadius: 3,
                      background: pct > 50 ? "#1AE8A0" : pct > 20 ? "#E8C81A" : "#FF6B6B",
                    }} />
                  </div>
                </div>
              );
            })}
          </div>

          {/* Recent activity */}
          <div className="hrm-card">
            <h3 style={{ fontSize: 14, fontFamily: "Syne, sans-serif", marginBottom: 14 }}>Recente activiteit</h3>
            {RECENT_REQUESTS.map((r, i) => (
              <div key={i} style={{
                display: "flex", alignItems: "center", gap: 10,
                padding: "10px 0",
                borderBottom: i < RECENT_REQUESTS.length - 1 ? "1px solid var(--border)" : "none",
              }}>
                <div style={{
                  width: 32, height: 32, borderRadius: 8,
                  background: r.type === "Verlof" ? "rgba(26,122,232,0.2)" : "rgba(232,97,26,0.2)",
                  display: "flex", alignItems: "center", justifyContent: "center",
                  flexShrink: 0,
                }}>
                  {r.type === "Verlof" ? <CalendarDays size={14} color="#6BB8FF" /> : <Receipt size={14} color="#F07840" />}
                </div>
                <div style={{ flex: 1 }}>
                  <p style={{ fontSize: 12, fontWeight: 500 }}>{r.desc}</p>
                  <p style={{ fontSize: 10, color: "var(--text-secondary)" }}>{r.date}</p>
                </div>
                <span className={`badge ${r.status === "approved" ? "badge-approved" : "badge-pending"}`}>
                  {r.status === "approved" ? "Goedgekeurd" : "In behandeling"}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Right column: onboarding checklist */}
        <div className="hrm-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
            <h3 style={{ fontSize: 14, fontFamily: "Syne, sans-serif" }}>Onboarding</h3>
            <span style={{ fontSize: 11, color: "var(--text-secondary)" }}>
              {ONBOARDING_CHECKLIST.filter(i => i.done).length}/{ONBOARDING_CHECKLIST.length}
            </span>
          </div>

          {/* Progress bar */}
          <div style={{ height: 5, background: "rgba(255,255,255,0.08)", borderRadius: 3, marginBottom: 16 }}>
            <div style={{
              width: `${(ONBOARDING_CHECKLIST.filter(i => i.done).length / ONBOARDING_CHECKLIST.length) * 100}%`,
              height: "100%", borderRadius: 3, background: "var(--orange)",
              transition: "width 0.5s",
            }} />
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {ONBOARDING_CHECKLIST.map((item, i) => (
              <div key={i} style={{
                display: "flex", alignItems: "center", gap: 10,
                padding: "8px 10px", borderRadius: 8,
                background: item.done ? "rgba(26,232,160,0.06)" : "rgba(255,255,255,0.04)",
              }}>
                {item.done ? (
                  <CheckCircle size={15} color="#1AE8A0" style={{ flexShrink: 0 }} />
                ) : (
                  <Clock size={15} color="var(--text-tertiary)" style={{ flexShrink: 0 }} />
                )}
                <span style={{
                  fontSize: 12,
                  color: item.done ? "var(--text-secondary)" : "var(--text-primary)",
                  textDecoration: item.done ? "line-through" : "none",
                }}>
                  {item.label}
                </span>
              </div>
            ))}
          </div>

          <div style={{ marginTop: 16, padding: "10px 12px", background: "rgba(232,97,26,0.1)", borderRadius: 8, border: "1px solid rgba(232,97,26,0.2)" }}>
            <p style={{ fontSize: 11, color: "var(--orange)", fontWeight: 500, marginBottom: 2 }}>
              NOVA · je onboarding assistent
            </p>
            <p style={{ fontSize: 11, color: "var(--text-secondary)" }}>
              Heb je vragen over je eerste weken? Stel ze aan NOVA via HERA chat.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
