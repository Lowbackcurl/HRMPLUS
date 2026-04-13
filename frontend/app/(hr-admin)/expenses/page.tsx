"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { expenseApi } from "@/lib/api";
import { CheckCircle, XCircle, Eye } from "lucide-react";

const STATUS_LABELS: Record<string, { label: string; cls: string }> = {
  pending:         { label: "Ingediend",   cls: "badge-pending" },
  felix_reviewed:  { label: "FELIX ✓",    cls: "badge-ai" },
  approved:        { label: "Goedgekeurd", cls: "badge-approved" },
  rejected:        { label: "Afgewezen",   cls: "badge-rejected" },
};

const CAT_ICONS: Record<string, string> = {
  travel: "✈️", meals: "🍽️", equipment: "🖥️",
  training: "📚", accommodation: "🏨", other: "🧾",
};

const MOCK: any[] = [
  { id: "cl-001", employee_name: "M. van Dijk",  category: "travel",      description: "Treinreis Amsterdam-Utrecht", date_incurred: "2026-04-08", amount: "124.00", status: "approved",        felix_auto_approved: true },
  { id: "cl-002", employee_name: "J. Bakker",    category: "meals",       description: "Teamlunch klant",             date_incurred: "2026-04-07", amount: "38.50",  status: "felix_reviewed",  felix_auto_approved: false },
  { id: "cl-003", employee_name: "R. Linden",    category: "equipment",   description: "Webcam thuiswerken",          date_incurred: "2026-04-06", amount: "340.00", status: "pending",         felix_auto_approved: false },
  { id: "cl-004", employee_name: "A. Koops",     category: "training",    description: "AWS certificaat",             date_incurred: "2026-04-05", amount: "890.00", status: "approved",        felix_auto_approved: true },
  { id: "cl-005", employee_name: "S. Pieters",   category: "travel",      description: "Auto km vergoeding",          date_incurred: "2026-04-04", amount: "67.20",  status: "pending",         felix_auto_approved: false },
  { id: "cl-006", employee_name: "K. de Boer",   category: "accommodation", description: "Hotel conferentie",         date_incurred: "2026-04-03", amount: "185.00", status: "pending",         felix_auto_approved: false },
  { id: "cl-007", employee_name: "T. Janssen",   category: "meals",       description: "Diner leverancier",           date_incurred: "2026-04-02", amount: "92.40",  status: "approved",        felix_auto_approved: true },
];

export default function ExpensesPage() {
  const [filter, setFilter] = useState("all");
  const qc = useQueryClient();

  const { data } = useQuery({
    queryKey: ["expenses", "all"],
    queryFn: () => expenseApi.listClaims({ page_size: "50" }),
  });

  const approveMut = useMutation({
    mutationFn: (id: string) => expenseApi.approveClaim(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["expenses"] }),
  });

  const rejectMut = useMutation({
    mutationFn: (id: string) => expenseApi.rejectClaim(id, "Afgewezen door manager"),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["expenses"] }),
  });

  const rows: any[] = data?.results ?? MOCK;
  const filtered = filter === "all" ? rows : rows.filter(r => r.status === filter);

  const totalPending = rows
    .filter(r => r.status === "pending" || r.status === "felix_reviewed")
    .reduce((s, r) => s + parseFloat(r.amount), 0);

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: 22, fontFamily: "Syne, sans-serif", marginBottom: 4 }}>Declaraties</h1>
          <p style={{ fontSize: 13, color: "var(--text-secondary)" }}>
            € {totalPending.toFixed(2)} in behandeling · FELIX controleert automatisch op beleid en duplicaten
          </p>
        </div>
        <button className="btn-primary">+ Declaratie toevoegen</button>
      </div>

      {/* Summary cards */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 12, marginBottom: 24 }}>
        {[
          { label: "In behandeling", value: rows.filter(r => r.status === "pending").length, cls: "badge-pending" },
          { label: "FELIX review",   value: rows.filter(r => r.status === "felix_reviewed").length, cls: "badge-ai" },
          { label: "Goedgekeurd",    value: rows.filter(r => r.status === "approved").length, cls: "badge-approved" },
          { label: "Afgewezen",      value: rows.filter(r => r.status === "rejected").length, cls: "badge-rejected" },
        ].map(c => (
          <div key={c.label} className="hrm-card" style={{ textAlign: "center" }}>
            <p style={{ fontSize: 28, fontFamily: "Syne, sans-serif", fontWeight: 700 }}>{c.value}</p>
            <span className={`badge ${c.cls}`} style={{ marginTop: 4 }}>{c.label}</span>
          </div>
        ))}
      </div>

      {/* Filter tabs */}
      <div style={{ display: "flex", gap: 4, marginBottom: 20 }}>
        {["all", "pending", "felix_reviewed", "approved", "rejected"].map(s => (
          <button
            key={s}
            onClick={() => setFilter(s)}
            style={{
              padding: "6px 14px", borderRadius: 20, fontSize: 12, fontWeight: 500,
              border: "none", cursor: "pointer",
              background: filter === s ? "var(--orange)" : "rgba(255,255,255,0.07)",
              color: filter === s ? "#fff" : "var(--text-secondary)",
            }}
          >
            {s === "all" ? "Alle" : s === "pending" ? "Ingediend" : s === "felix_reviewed" ? "FELIX" : s === "approved" ? "Goedgekeurd" : "Afgewezen"}
          </button>
        ))}
      </div>

      {/* Table */}
      <div className="hrm-card" style={{ padding: 0, overflow: "hidden" }}>
        <div style={{
          display: "grid", gridTemplateColumns: "36px 1fr 1fr 2fr 90px 100px 80px",
          gap: 0, padding: "10px 20px", borderBottom: "1px solid var(--border)",
          fontSize: 10, textTransform: "uppercase", letterSpacing: 1, color: "var(--text-tertiary)",
        }}>
          <div />
          <div>Medewerker</div>
          <div>Categorie</div>
          <div>Omschrijving</div>
          <div>Datum</div>
          <div>Bedrag</div>
          <div>Status</div>
        </div>

        {filtered.map((claim, i) => {
          const s = STATUS_LABELS[claim.status] ?? { label: claim.status, cls: "badge-draft" };
          const icon = CAT_ICONS[claim.category] ?? "🧾";
          const initials = claim.employee_name?.split(" ").map((n: string) => n[0]).join("").slice(0, 2) ?? "??";

          return (
            <div
              key={claim.id}
              style={{
                display: "grid", gridTemplateColumns: "36px 1fr 1fr 2fr 90px 100px 80px",
                alignItems: "center", gap: 0,
                padding: "12px 20px",
                borderBottom: i < filtered.length - 1 ? "1px solid var(--border)" : "none",
              }}
            >
              <div style={{ fontSize: 18 }}>{icon}</div>

              <div>
                <p style={{ fontSize: 12, fontWeight: 500 }}>{claim.employee_name}</p>
                {claim.felix_auto_approved && (
                  <span className="badge badge-ai" style={{ fontSize: 9 }}>auto</span>
                )}
              </div>

              <div style={{ fontSize: 12, color: "var(--text-secondary)", textTransform: "capitalize" }}>
                {claim.category}
              </div>

              <div style={{ fontSize: 12 }}>{claim.description}</div>

              <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>{claim.date_incurred}</div>

              <div style={{ fontFamily: "Syne, sans-serif", fontWeight: 700, fontSize: 13 }}>
                € {parseFloat(claim.amount).toFixed(2)}
              </div>

              <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
                <span className={`badge ${s.cls}`} style={{ fontSize: 9 }}>{s.label}</span>
                {(claim.status === "pending" || claim.status === "felix_reviewed") && (
                  <div style={{ display: "flex", gap: 3, marginLeft: 4 }}>
                    <button
                      onClick={() => approveMut.mutate(claim.id)}
                      style={{
                        width: 22, height: 22, borderRadius: "50%", border: "none",
                        background: "rgba(26,232,160,0.2)", color: "#1AE8A0",
                        cursor: "pointer", display: "flex", alignItems: "center", justifyContent: "center",
                      }}
                    ><CheckCircle size={11} /></button>
                    <button
                      onClick={() => rejectMut.mutate(claim.id)}
                      style={{
                        width: 22, height: 22, borderRadius: "50%", border: "none",
                        background: "rgba(255,107,107,0.2)", color: "#FF6B6B",
                        cursor: "pointer", display: "flex", alignItems: "center", justifyContent: "center",
                      }}
                    ><XCircle size={11} /></button>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
