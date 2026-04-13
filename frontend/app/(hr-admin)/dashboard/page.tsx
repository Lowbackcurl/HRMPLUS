"use client";

import { useQuery } from "@tanstack/react-query";
import { expenseApi, leaveApi, employeeApi } from "@/lib/api";

// ─── Stat card ───────────────────────────────────────────────────────────────
function StatCard({
  label, value, sub, orange = false,
}: {
  label: string; value: string; sub: string; orange?: boolean;
}) {
  return (
    <div className="hrm-card" style={orange ? { background: "var(--orange)", border: "none" } : {}}>
      <p style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1,
        color: orange ? "rgba(255,255,255,0.8)" : "var(--text-secondary)",
        marginBottom: 8 }}>{label}</p>
      <p style={{ fontFamily: "Syne, sans-serif", fontWeight: 700, fontSize: 32,
        lineHeight: 1 }}>{value}</p>
      <p style={{ fontSize: 11, color: orange ? "rgba(255,255,255,0.75)" : "var(--text-secondary)",
        marginTop: 6 }}>{sub}</p>
    </div>
  );
}

// ─── Agent status row ────────────────────────────────────────────────────────
const AGENTS = [
  { id: "aria",  label: "ARIA",  sub: "4 CV's in wachtrij",   color: "#E8611A", active: true },
  { id: "lena",  label: "LENA",  sub: "3 verzoeken",          color: "#1A7AE8", active: true },
  { id: "petra", label: "PETRA", sub: "Cyclus in 12d",        color: "#6B1AE8", active: false },
  { id: "nova",  label: "NOVA",  sub: "2 nieuwe medewerkers", color: "#1AE8A0", active: true },
  { id: "plex",  label: "PLEX",  sub: "Weekplan klaar",       color: "#E8C81A", active: true },
  { id: "felix", label: "FELIX", sub: "7 gecontroleerd",      color: "#1AE8E8", active: true },
  { id: "hera",  label: "HERA",  sub: "23 vragen vandaag",    color: "#E81A6B", active: true },
];

function AgentRow({ agent }: { agent: typeof AGENTS[0] }) {
  return (
    <div style={{
      display: "flex", alignItems: "center", gap: 10,
      padding: "10px 12px", background: "rgba(255,255,255,0.07)",
      borderRadius: 10, cursor: "pointer", transition: "background 0.15s",
    }}
      onMouseEnter={e => (e.currentTarget.style.background = "rgba(255,255,255,0.12)")}
      onMouseLeave={e => (e.currentTarget.style.background = "rgba(255,255,255,0.07)")}
    >
      <div style={{
        width: 32, height: 32, borderRadius: 8,
        background: agent.color, display: "flex",
        alignItems: "center", justifyContent: "center",
        fontSize: 10, fontWeight: 700, flexShrink: 0,
        color: ["#1AE8A0", "#E8C81A", "#1AE8E8"].includes(agent.color) ? "#0D3D2C" : "#fff",
      }}>
        {agent.label.slice(0, 2)}
      </div>
      <div style={{ flex: 1 }}>
        <span style={{ fontSize: 13, fontWeight: 500 }}>{agent.label}</span>
        <span style={{ fontSize: 11, color: "var(--text-secondary)", marginLeft: 6 }}>
          · {agent.sub}
        </span>
      </div>
      <span className={`badge ${agent.active ? "badge-approved" : "badge-draft"}`}>
        {agent.active ? "actief" : "idle"}
      </span>
    </div>
  );
}

// ─── Leave row ───────────────────────────────────────────────────────────────
function LeaveRow({ req }: { req: any }) {
  const initials = req.employee_name?.split(" ").map((n: string) => n[0]).join("").slice(0, 2) ?? "?";
  return (
    <div style={{
      display: "flex", alignItems: "center", gap: 10,
      padding: "10px 0", borderBottom: "1px solid var(--border)",
    }}>
      <div style={{
        width: 28, height: 28, borderRadius: "50%",
        background: "var(--plum-mid)", display: "flex",
        alignItems: "center", justifyContent: "center",
        fontSize: 10, fontWeight: 600, flexShrink: 0,
      }}>{initials}</div>
      <div style={{ flex: 1 }}>
        <p style={{ fontSize: 12, fontWeight: 500 }}>{req.employee_name}</p>
        <p style={{ fontSize: 11, color: "var(--text-secondary)" }}>
          {req.start_date} – {req.end_date}
        </p>
      </div>
      <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: 3 }}>
        <span className={`badge ${req.status === "approved" ? "badge-approved" : "badge-pending"}`}>
          {req.status === "approved" ? "Goedgekeurd" : "In behandeling"}
        </span>
        {req.lena_auto_approved && (
          <span className="badge badge-ai">LENA auto</span>
        )}
      </div>
    </div>
  );
}

// ─── Planning mini grid ──────────────────────────────────────────────────────
const DAYS = ["Ma", "Di", "Wo", "Do", "Vr"];
const CELL_COLORS: Record<string, { bg: string; color: string; label: string }> = {
  office:      { bg: "rgba(26,232,160,0.2)",  color: "#1AE8A0", label: "Kantoor" },
  remote:      { bg: "rgba(26,122,232,0.2)",  color: "#6BB8FF", label: "Thuis" },
  leave:       { bg: "rgba(232,97,26,0.2)",   color: "#F07840", label: "Verlof" },
  unavailable: { bg: "rgba(255,255,255,0.07)", color: "var(--text-secondary)", label: "Vrij" },
  partial:     { bg: "rgba(232,200,26,0.2)",  color: "#E8C81A", label: "Deels" },
};

const MOCK_PLANNING = [
  { name: "M. van Dijk", slots: ["office","office","remote","office","office"] },
  { name: "J. Bakker",   slots: ["remote","remote","office","leave","leave"] },
  { name: "R. Linden",   slots: ["office","partial","office","remote","office"] },
  { name: "A. Koops",    slots: ["unavailable","office","office","office","remote"] },
  { name: "S. Pieters",  slots: ["office","office","leave","leave","leave"] },
];

function PlanningGrid() {
  return (
    <div>
      {/* Header */}
      <div style={{ display: "grid", gridTemplateColumns: "80px repeat(5,1fr)", gap: 4, marginBottom: 6 }}>
        <div />
        {DAYS.map(d => (
          <div key={d} style={{ textAlign: "center", fontSize: 10,
            color: "var(--text-secondary)" }}>{d}</div>
        ))}
      </div>
      {/* Rows */}
      {MOCK_PLANNING.map(row => (
        <div key={row.name} style={{
          display: "grid", gridTemplateColumns: "80px repeat(5,1fr)",
          gap: 4, marginBottom: 4,
        }}>
          <div style={{ fontSize: 11, color: "var(--text-secondary)",
            display: "flex", alignItems: "center" }}>
            {row.name.split(" ")[0]}
          </div>
          {row.slots.map((slot, i) => {
            const c = CELL_COLORS[slot] ?? CELL_COLORS.unavailable;
            return (
              <div key={i} style={{
                height: 26, borderRadius: 5, background: c.bg,
                display: "flex", alignItems: "center", justifyContent: "center",
                fontSize: 9, fontWeight: 500, color: c.color,
              }}>{c.label}</div>
            );
          })}
        </div>
      ))}
      {/* Legend */}
      <div style={{ display: "flex", gap: 12, marginTop: 10, flexWrap: "wrap" }}>
        {Object.entries(CELL_COLORS).map(([key, val]) => (
          <span key={key} style={{ display: "flex", alignItems: "center", gap: 4,
            fontSize: 9, color: "var(--text-secondary)" }}>
            <span style={{ width: 8, height: 8, borderRadius: 2,
              background: val.bg, display: "inline-block" }} />
            {val.label}
          </span>
        ))}
      </div>
    </div>
  );
}

// ─── HERA chat ───────────────────────────────────────────────────────────────
function HeraChat() {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10, height: "100%" }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
        <div style={{ width: 8, height: 8, borderRadius: "50%", background: "var(--green)",
          animation: "pulse 2s infinite" }} />
        <div>
          <p style={{ fontSize: 13, fontWeight: 600 }}>HERA · HR Assistent</p>
          <p style={{ fontSize: 10, color: "var(--text-secondary)" }}>24/7 beschikbaar · Claude</p>
        </div>
      </div>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 8 }}>
        {[
          { role: "hera", text: "Goedemorgen! Waarmee kan ik je helpen?" },
          { role: "user", text: "Hoeveel vakantiedagen heeft M. van Dijk nog?" },
          { role: "hera", text: "M. van Dijk heeft nog 12 vakantiedagen over in 2026. Het verlofverzoek van 14–18 april is nog in behandeling." },
          { role: "user", text: "Keur het verzoek goed." },
          { role: "hera", text: "✓ Verlofverzoek goedgekeurd. M. van Dijk ontvangt een bevestiging en de planning is bijgewerkt." },
        ].map((msg, i) => (
          <div key={i} style={{
            display: "flex", gap: 8, flexDirection: msg.role === "user" ? "row-reverse" : "row",
          }}>
            <div style={{
              width: 24, height: 24, borderRadius: "50%", flexShrink: 0,
              background: msg.role === "hera" ? "var(--plum-light)" : "var(--plum-mid)",
              display: "flex", alignItems: "center", justifyContent: "center",
              fontSize: 8, fontWeight: 700,
            }}>
              {msg.role === "hera" ? "HE" : "SR"}
            </div>
            <div style={{
              background: msg.role === "user" ? "var(--orange)" : "rgba(255,255,255,0.1)",
              borderRadius: msg.role === "user" ? "8px 0 8px 8px" : "0 8px 8px 8px",
              padding: "8px 10px", fontSize: 11, lineHeight: 1.5, maxWidth: "85%",
            }}>
              {msg.text}
            </div>
          </div>
        ))}
      </div>
      <div style={{ display: "flex", gap: 8, marginTop: 4 }}>
        <input
          className="hrm-input"
          placeholder="Stel een vraag aan HERA…"
          style={{ fontSize: 11, padding: "7px 14px" }}
        />
        <button style={{
          background: "var(--orange)", border: "none", borderRadius: "50%",
          width: 32, height: 32, cursor: "pointer",
          display: "flex", alignItems: "center", justifyContent: "center",
          color: "#fff", fontSize: 14, flexShrink: 0,
        }}>→</button>
      </div>
    </div>
  );
}

// ─── Dashboard page ──────────────────────────────────────────────────────────
export default function DashboardPage() {
  const { data: pending } = useQuery({
    queryKey: ["expenses", "pending"],
    queryFn: () => expenseApi.pendingApproval(),
  });

  const { data: leaveRequests } = useQuery({
    queryKey: ["leave", "recent"],
    queryFn: () => leaveApi.listRequests({ page_size: "4" }),
  });

  const today = new Date();
  const hour = today.getHours();
  const greeting = hour < 12 ? "Goedemorgen" : hour < 18 ? "Goedemiddag" : "Goedenavond";

  return (
    <div>
      {/* Page header */}
      <div style={{ marginBottom: 24 }}>
        <h1 style={{ fontSize: 24, fontFamily: "Syne, sans-serif", marginBottom: 4 }}>
          {greeting}, Sarah 👋
        </h1>
        <p style={{ color: "var(--text-secondary)", fontSize: 14 }}>
          {today.toLocaleDateString("nl-NL", { weekday: "long", day: "numeric", month: "long", year: "numeric" })}
          {" · "}150 medewerkers
        </p>
      </div>

      {/* Stats */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 16, marginBottom: 24 }}>
        <StatCard label="Medewerkers" value="150" sub="+3 in onboarding" orange />
        <StatCard label="Verlofverzoeken" value="8" sub="3 wachten op goedkeuring" />
        <StatCard label="Open vacatures" value="4" sub="12 CV's gescreend door ARIA" />
        <StatCard
          label="Declaraties open"
          value={`€ ${pending?.reduce((s: number, c: any) => s + parseFloat(c.amount), 0).toFixed(0) ?? "2.840"}`}
          sub={`${pending?.length ?? 7} claims · 5 automatisch goedgekeurd`}
        />
      </div>

      {/* Agent status + Leave */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 24 }}>
        <div className="hrm-card">
          <div style={{ display: "flex", justifyContent: "space-between",
            alignItems: "center", marginBottom: 16 }}>
            <h3 style={{ fontSize: 14, fontFamily: "Syne, sans-serif" }}>AI agents · status</h3>
            <a href="/agents" style={{ fontSize: 11, color: "var(--orange)", textDecoration: "none" }}>
              Bekijk alle →
            </a>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {AGENTS.map(a => <AgentRow key={a.id} agent={a} />)}
          </div>
        </div>

        <div className="hrm-card">
          <div style={{ display: "flex", justifyContent: "space-between",
            alignItems: "center", marginBottom: 16 }}>
            <h3 style={{ fontSize: 14, fontFamily: "Syne, sans-serif" }}>Verlof · recent</h3>
            <a href="/leave" style={{ fontSize: 11, color: "var(--orange)", textDecoration: "none" }}>
              Beheren →
            </a>
          </div>
          {(leaveRequests?.results ?? [
            { employee_name: "M. van Dijk", start_date: "14 apr", end_date: "18 apr", status: "submitted", lena_auto_approved: false },
            { employee_name: "J. Bakker",   start_date: "21 apr", end_date: "22 apr", status: "approved",  lena_auto_approved: true },
            { employee_name: "R. Linden",   start_date: "28 apr", end_date: "2 mei",  status: "submitted", lena_auto_approved: false },
            { employee_name: "A. Koops",    start_date: "7 mei",  end_date: "9 mei",  status: "approved",  lena_auto_approved: true },
          ]).map((req: any, i: number) => <LeaveRow key={i} req={req} />)}
        </div>
      </div>

      {/* Planning + Expenses + HERA */}
      <div style={{ display: "grid", gridTemplateColumns: "1.6fr 1fr", gap: 16 }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          {/* Planning grid */}
          <div className="hrm-card">
            <div style={{ display: "flex", justifyContent: "space-between",
              alignItems: "center", marginBottom: 16 }}>
              <h3 style={{ fontSize: 14, fontFamily: "Syne, sans-serif" }}>Team planning · deze week</h3>
              <a href="/planning" style={{ fontSize: 11, color: "var(--orange)", textDecoration: "none" }}>
                Volledig overzicht →
              </a>
            </div>
            <PlanningGrid />
          </div>

          {/* Recent expenses */}
          <div className="hrm-card">
            <div style={{ display: "flex", justifyContent: "space-between",
              alignItems: "center", marginBottom: 16 }}>
              <h3 style={{ fontSize: 14, fontFamily: "Syne, sans-serif" }}>Declaraties · recent</h3>
              <a href="/expenses" style={{ fontSize: 11, color: "var(--orange)", textDecoration: "none" }}>
                Alle claims →
              </a>
            </div>
            {[
              { name: "M. van Dijk", cat: "Reiskosten",  date: "8 apr", amount: 124, auto: true },
              { name: "J. Bakker",   cat: "Maaltijden",  date: "7 apr", amount: 38,  auto: true },
              { name: "R. Linden",   cat: "Apparatuur",  date: "6 apr", amount: 340, auto: false },
              { name: "A. Koops",    cat: "Opleiding",   date: "5 apr", amount: 890, auto: true },
            ].map((exp, i) => (
              <div key={i} style={{
                display: "flex", alignItems: "center", gap: 10,
                padding: "9px 0", borderBottom: i < 3 ? "1px solid var(--border)" : "none",
              }}>
                <div style={{ fontSize: 18, width: 28, textAlign: "center" }}>
                  {["✈️","🍽️","🛒","📚"][i]}
                </div>
                <div style={{ flex: 1 }}>
                  <p style={{ fontSize: 12, fontWeight: 500 }}>{exp.name}</p>
                  <p style={{ fontSize: 11, color: "var(--text-secondary)" }}>
                    {exp.cat} · {exp.date}
                  </p>
                </div>
                <span style={{ fontFamily: "Syne, sans-serif", fontSize: 13, fontWeight: 700 }}>
                  € {exp.amount}
                </span>
                {exp.auto
                  ? <span className="badge badge-ai" style={{ marginLeft: 6 }}>FELIX ✓</span>
                  : <span className="badge badge-pending" style={{ marginLeft: 6 }}>Review</span>}
              </div>
            ))}
          </div>
        </div>

        {/* HERA chat */}
        <div className="hrm-card" style={{ background: "var(--bg-sidebar)", minHeight: 500 }}>
          <HeraChat />
        </div>
      </div>

      <style>{`
        @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.4} }
      `}</style>
    </div>
  );
}
