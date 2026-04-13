"use client";

import { useState } from "react";
import { CreditCard, Download, AlertCircle } from "lucide-react";

const MOCK_RECORDS: any[] = [
  { id: "pr-001", employee_name: "M. van Dijk",  period: "2026-03", gross: 5200, expense_reimb: 124, net: 3540, status: "paid", paid_at: "2026-03-28" },
  { id: "pr-002", employee_name: "J. Bakker",    period: "2026-03", gross: 4100, expense_reimb: 38,  net: 2820, status: "paid", paid_at: "2026-03-28" },
  { id: "pr-003", employee_name: "R. Linden",    period: "2026-03", gross: 3800, expense_reimb: 0,   net: 2600, status: "paid", paid_at: "2026-03-28" },
  { id: "pr-004", employee_name: "A. Koops",     period: "2026-03", gross: 4400, expense_reimb: 67,  net: 3010, status: "paid", paid_at: "2026-03-28" },
  { id: "pr-005", employee_name: "S. Pieters",   period: "2026-03", gross: 6800, expense_reimb: 890, net: 4850, status: "paid", paid_at: "2026-03-28" },
  { id: "pr-006", employee_name: "K. de Boer",   period: "2026-03", gross: 4600, expense_reimb: 185, net: 3180, status: "paid", paid_at: "2026-03-28" },
  { id: "pr-007", employee_name: "T. Janssen",   period: "2026-03", gross: 5100, expense_reimb: 0,   net: 3500, status: "pending", paid_at: null },
  { id: "pr-008", employee_name: "L. Smit",      period: "2026-03", gross: 4200, expense_reimb: 92,  net: 2890, status: "pending", paid_at: null },
];

const PERIODS = ["2026-03", "2026-02", "2026-01", "2025-12"];

export default function PayrollPage() {
  const [period, setPeriod] = useState("2026-03");
  const records = MOCK_RECORDS.filter(r => r.period === period);

  const totalGross = records.reduce((s, r) => s + r.gross, 0);
  const totalNet   = records.reduce((s, r) => s + r.net, 0);
  const totalExp   = records.reduce((s, r) => s + r.expense_reimb, 0);

  function formatEur(n: number) {
    return `€ ${n.toLocaleString("nl-NL")}`;
  }

  function periodLabel(p: string) {
    const [y, m] = p.split("-");
    const date = new Date(+y, +m - 1, 1);
    return date.toLocaleDateString("nl-NL", { month: "long", year: "numeric" });
  }

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: 22, fontFamily: "Syne, sans-serif", marginBottom: 4 }}>Payroll</h1>
          <p style={{ fontSize: 13, color: "var(--text-secondary)" }}>
            Nmbrs integratie · alleen zichtbaar voor HR-admins
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button className="btn-ghost" style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12 }}>
            <Download size={13} /> Exporteren
          </button>
          <button className="btn-primary">Payroll uitvoeren</button>
        </div>
      </div>

      {/* Period selector */}
      <div style={{ display: "flex", gap: 4, marginBottom: 24 }}>
        {PERIODS.map(p => (
          <button
            key={p}
            onClick={() => setPeriod(p)}
            style={{
              padding: "7px 16px", borderRadius: 20, fontSize: 12, fontWeight: 500,
              border: "none", cursor: "pointer",
              background: period === p ? "var(--orange)" : "rgba(255,255,255,0.07)",
              color: period === p ? "#fff" : "var(--text-secondary)",
            }}
          >
            {periodLabel(p)}
          </button>
        ))}
      </div>

      {/* Totals */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 12, marginBottom: 24 }}>
        {[
          { label: "Totaal bruto", value: formatEur(totalGross), color: "var(--text-primary)" },
          { label: "Declaraties",  value: formatEur(totalExp),   color: "#6BB8FF" },
          { label: "Totaal netto", value: formatEur(totalNet),   color: "#1AE8A0" },
          { label: "Medewerkers",  value: `${records.length}`,   color: "var(--orange)" },
        ].map(s => (
          <div key={s.label} className="hrm-card">
            <p style={{ fontSize: 10, color: "var(--text-secondary)", textTransform: "uppercase", letterSpacing: 1, marginBottom: 8 }}>
              {s.label}
            </p>
            <p style={{ fontSize: 24, fontFamily: "Syne, sans-serif", fontWeight: 700, color: s.color }}>
              {s.value}
            </p>
          </div>
        ))}
      </div>

      {/* Admin-only notice */}
      <div style={{
        display: "flex", gap: 10, alignItems: "flex-start",
        background: "rgba(232,200,26,0.08)", border: "1px solid rgba(232,200,26,0.2)",
        borderRadius: 10, padding: "12px 16px", marginBottom: 20,
      }}>
        <AlertCircle size={15} color="#E8C81A" style={{ flexShrink: 0, marginTop: 1 }} />
        <p style={{ fontSize: 12, color: "#E8C81A", lineHeight: 1.5 }}>
          Salarisgegevens zijn alleen zichtbaar voor HR-admins en superusers.
          Alle toegang wordt gelogd voor auditdoeleinden.
        </p>
      </div>

      {/* Records table */}
      <div className="hrm-card" style={{ padding: 0, overflow: "hidden" }}>
        <div style={{
          display: "grid", gridTemplateColumns: "1fr 100px 110px 110px 90px 70px",
          padding: "10px 20px", borderBottom: "1px solid var(--border)",
          fontSize: 10, textTransform: "uppercase", letterSpacing: 1, color: "var(--text-tertiary)",
        }}>
          <div>Medewerker</div>
          <div>Bruto</div>
          <div>Declaraties</div>
          <div>Netto</div>
          <div>Status</div>
          <div>Strook</div>
        </div>

        {records.map((r, i) => (
          <div key={r.id} style={{
            display: "grid", gridTemplateColumns: "1fr 100px 110px 110px 90px 70px",
            alignItems: "center", padding: "12px 20px",
            borderBottom: i < records.length - 1 ? "1px solid var(--border)" : "none",
          }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <div style={{
                width: 28, height: 28, borderRadius: "50%", background: "var(--plum-mid)",
                display: "flex", alignItems: "center", justifyContent: "center",
                fontSize: 10, fontWeight: 600, flexShrink: 0,
              }}>
                {r.employee_name.split(" ").map((n: string) => n[0]).join("").slice(0, 2)}
              </div>
              <span style={{ fontSize: 13, fontWeight: 500 }}>{r.employee_name}</span>
            </div>

            <div style={{ fontFamily: "Syne, sans-serif", fontSize: 13 }}>
              € {r.gross.toLocaleString("nl-NL")}
            </div>

            <div style={{ fontSize: 13, color: r.expense_reimb > 0 ? "#6BB8FF" : "var(--text-secondary)" }}>
              {r.expense_reimb > 0 ? `+ € ${r.expense_reimb}` : "—"}
            </div>

            <div style={{ fontFamily: "Syne, sans-serif", fontSize: 13, fontWeight: 700, color: "#1AE8A0" }}>
              € {r.net.toLocaleString("nl-NL")}
            </div>

            <div>
              <span className={`badge ${r.status === "paid" ? "badge-approved" : "badge-pending"}`}>
                {r.status === "paid" ? "Uitbetaald" : "In wachtrij"}
              </span>
            </div>

            <div>
              <button style={{
                fontSize: 11, padding: "4px 10px", borderRadius: 20,
                background: "rgba(255,255,255,0.07)", border: "1px solid var(--border)",
                color: "var(--text-secondary)", cursor: "pointer",
              }}>
                PDF
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
