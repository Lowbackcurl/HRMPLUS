"use client";

import { useState } from "react";
import { TrendingUp, Target, MessageSquare, Star } from "lucide-react";

const RATINGS: Record<string, { label: string; color: string }> = {
  exceeds:       { label: "Overtreft",   color: "#1AE8A0" },
  meets:         { label: "Voldoet",     color: "#6BB8FF" },
  below:         { label: "Onder maat",  color: "#E8C81A" },
  unsatisfactory:{ label: "Onvoldoende", color: "#FF6B6B" },
};

const MOCK_CYCLES = [
  { id: "cycle-h1-2026", name: "H1 2026", status: "active", period: "jan – jun 2026", reviews: 12, pending_manager: 4 },
  { id: "cycle-h2-2025", name: "H2 2025", status: "completed", period: "jul – dec 2025", reviews: 38, pending_manager: 0 },
];

const MOCK_REVIEWS: any[] = [
  { id: "rv-001", employee_name: "M. van Dijk",   status: "draft",           petra_suggested_rating: "meets",   final_rating: null,    okr_score: 78 },
  { id: "rv-002", employee_name: "J. Bakker",     status: "manager_review",  petra_suggested_rating: "exceeds", final_rating: null,    okr_score: 92 },
  { id: "rv-003", employee_name: "R. Linden",     status: "finalised",       petra_suggested_rating: "meets",   final_rating: "meets", okr_score: 71 },
  { id: "rv-004", employee_name: "A. Koops",      status: "draft",           petra_suggested_rating: "below",   final_rating: null,    okr_score: 45 },
  { id: "rv-005", employee_name: "S. Pieters",    status: "employee_shared", petra_suggested_rating: "meets",   final_rating: "meets", okr_score: 80 },
  { id: "rv-006", employee_name: "K. de Boer",   status: "draft",           petra_suggested_rating: "exceeds", final_rating: null,    okr_score: 95 },
];

const STATUS_LABELS: Record<string, { label: string; cls: string }> = {
  draft:           { label: "Concept",        cls: "badge-draft" },
  manager_review:  { label: "Manager review", cls: "badge-pending" },
  employee_shared: { label: "Gedeeld",        cls: "badge-approved" },
  finalised:       { label: "Definitief",     cls: "badge-approved" },
};

function OKRBar({ score }: { score: number }) {
  const color = score >= 80 ? "#1AE8A0" : score >= 60 ? "#E8C81A" : "#FF6B6B";
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
      <div style={{ width: 60, height: 4, background: "rgba(255,255,255,0.1)", borderRadius: 2 }}>
        <div style={{ width: `${score}%`, height: "100%", borderRadius: 2, background: color }} />
      </div>
      <span style={{ fontSize: 11, color, fontFamily: "Syne, sans-serif", fontWeight: 700 }}>{score}%</span>
    </div>
  );
}

export default function PerformancePage() {
  const [activeCycle, setActiveCycle] = useState(MOCK_CYCLES[0].id);
  const [filter, setFilter] = useState("all");

  const cycle = MOCK_CYCLES.find(c => c.id === activeCycle)!;
  const reviews = filter === "all" ? MOCK_REVIEWS : MOCK_REVIEWS.filter(r => r.status === filter);

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: 22, fontFamily: "Syne, sans-serif", marginBottom: 4 }}>Performance</h1>
          <p style={{ fontSize: 13, color: "var(--text-secondary)" }}>
            PETRA genereert automatisch conceptbeoordelingen · managers finaliseren
          </p>
        </div>
        <button className="btn-primary">+ Cyclus starten</button>
      </div>

      {/* Cycle selector */}
      <div style={{ display: "flex", gap: 12, marginBottom: 24 }}>
        {MOCK_CYCLES.map(c => (
          <div
            key={c.id}
            className="hrm-card"
            onClick={() => setActiveCycle(c.id)}
            style={{
              cursor: "pointer", flex: "0 0 220px",
              border: activeCycle === c.id ? "1px solid var(--orange)" : "1px solid var(--border)",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
              <span style={{ fontSize: 14, fontFamily: "Syne, sans-serif", fontWeight: 700 }}>{c.name}</span>
              <span className={`badge ${c.status === "active" ? "badge-approved" : "badge-draft"}`}>
                {c.status === "active" ? "Actief" : "Afgerond"}
              </span>
            </div>
            <p style={{ fontSize: 11, color: "var(--text-secondary)", marginBottom: 8 }}>{c.period}</p>
            <div style={{ fontSize: 11, color: "var(--text-secondary)" }}>
              {c.reviews} beoordelingen · {c.pending_manager} wachten op manager
            </div>
          </div>
        ))}
      </div>

      {/* Stats row */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 12, marginBottom: 24 }}>
        {[
          { label: "Concepten klaar", value: MOCK_REVIEWS.filter(r => r.status === "draft").length, icon: <TrendingUp size={14} />, color: "#6B1AE8" },
          { label: "Bij manager",     value: MOCK_REVIEWS.filter(r => r.status === "manager_review").length, icon: <MessageSquare size={14} />, color: "#E8611A" },
          { label: "Gedeeld",         value: MOCK_REVIEWS.filter(r => r.status === "employee_shared").length, icon: <Target size={14} />, color: "#1AE8A0" },
          { label: "Definitief",      value: MOCK_REVIEWS.filter(r => r.status === "finalised").length, icon: <Star size={14} />, color: "#6BB8FF" },
        ].map(s => (
          <div key={s.label} className="hrm-card" style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div style={{
              width: 36, height: 36, borderRadius: 8,
              background: `${s.color}22`, color: s.color,
              display: "flex", alignItems: "center", justifyContent: "center",
            }}>{s.icon}</div>
            <div>
              <p style={{ fontSize: 24, fontFamily: "Syne, sans-serif", fontWeight: 700 }}>{s.value}</p>
              <p style={{ fontSize: 10, color: "var(--text-secondary)" }}>{s.label}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Filter tabs */}
      <div style={{ display: "flex", gap: 4, marginBottom: 16 }}>
        {["all", "draft", "manager_review", "employee_shared", "finalised"].map(f => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            style={{
              padding: "6px 14px", borderRadius: 20, fontSize: 12,
              border: "none", cursor: "pointer",
              background: filter === f ? "var(--orange)" : "rgba(255,255,255,0.07)",
              color: filter === f ? "#fff" : "var(--text-secondary)",
            }}
          >
            {f === "all" ? "Alle" : STATUS_LABELS[f]?.label ?? f}
          </button>
        ))}
      </div>

      {/* Reviews table */}
      <div className="hrm-card" style={{ padding: 0, overflow: "hidden" }}>
        <div style={{
          display: "grid", gridTemplateColumns: "1fr 120px 140px 120px 80px",
          padding: "10px 20px", borderBottom: "1px solid var(--border)",
          fontSize: 10, textTransform: "uppercase", letterSpacing: 1, color: "var(--text-tertiary)",
        }}>
          <div>Medewerker</div>
          <div>OKR score</div>
          <div>PETRA advies</div>
          <div>Status</div>
          <div>Actie</div>
        </div>

        {reviews.map((rev, i) => {
          const petra = RATINGS[rev.petra_suggested_rating];
          const final = rev.final_rating ? RATINGS[rev.final_rating] : null;
          const s = STATUS_LABELS[rev.status];

          return (
            <div key={rev.id} style={{
              display: "grid", gridTemplateColumns: "1fr 120px 140px 120px 80px",
              alignItems: "center", padding: "12px 20px",
              borderBottom: i < reviews.length - 1 ? "1px solid var(--border)" : "none",
            }}>
              <div>
                <p style={{ fontSize: 13, fontWeight: 500 }}>{rev.employee_name}</p>
                {final && final !== petra && (
                  <p style={{ fontSize: 10, color: "var(--text-secondary)" }}>
                    Definitief: <span style={{ color: final.color }}>{final.label}</span>
                  </p>
                )}
              </div>

              <div><OKRBar score={rev.okr_score} /></div>

              <div>
                {petra && (
                  <span style={{
                    fontSize: 11, padding: "3px 8px", borderRadius: 20,
                    background: `${petra.color}22`, color: petra.color, fontWeight: 500,
                  }}>
                    PETRA: {petra.label}
                  </span>
                )}
              </div>

              <div>
                {s && <span className={`badge ${s.cls}`}>{s.label}</span>}
              </div>

              <div>
                <button className="btn-ghost" style={{ fontSize: 11, padding: "5px 12px" }}>
                  {rev.status === "draft" || rev.status === "manager_review" ? "Beoordelen" : "Bekijken"}
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
