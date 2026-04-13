"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { leaveApi } from "@/lib/api";
import { useLeaveRealtime } from "@/lib/realtime";
import { CheckCircle, XCircle, Clock, Filter, Search } from "lucide-react";

type Status = "all" | "submitted" | "approved" | "rejected" | "lena_reviewed";

const STATUS_LABELS: Record<string, { label: string; cls: string }> = {
  submitted:     { label: "Ingediend",  cls: "badge-pending" },
  lena_reviewed: { label: "LENA",       cls: "badge-ai" },
  approved:      { label: "Goedgekeurd", cls: "badge-approved" },
  rejected:      { label: "Afgewezen",  cls: "badge-rejected" },
};

const LEAVE_TYPE_LABELS: Record<string, string> = {
  annual:   "Jaarlijks verlof",
  sick:     "Ziekteverlof",
  parental: "Ouderschapsverlof",
  unpaid:   "Onbetaald",
  special:  "Bijzonder verlof",
};

// ─── Mock data (used when API unavailable) ───────────────────────────────────
const MOCK: any[] = [
  { id: "lr-001", employee_name: "M. van Dijk",  leave_type: "annual", start_date: "2026-04-14", end_date: "2026-04-18", days_requested: 5, status: "submitted",     lena_auto_approved: false, employee_note: "" },
  { id: "lr-002", employee_name: "J. Bakker",    leave_type: "annual", start_date: "2026-04-21", end_date: "2026-04-22", days_requested: 2, status: "approved",      lena_auto_approved: true,  employee_note: "Weekendje weg" },
  { id: "lr-003", employee_name: "R. Linden",    leave_type: "sick",   start_date: "2026-04-10", end_date: "2026-04-10", days_requested: 1, status: "approved",      lena_auto_approved: false, employee_note: "" },
  { id: "lr-004", employee_name: "A. Koops",     leave_type: "annual", start_date: "2026-05-07", end_date: "2026-05-09", days_requested: 3, status: "lena_reviewed", lena_auto_approved: false, employee_note: "Familiebijeenkomst" },
  { id: "lr-005", employee_name: "S. Pieters",   leave_type: "annual", start_date: "2026-04-28", end_date: "2026-05-02", days_requested: 5, status: "submitted",     lena_auto_approved: false, employee_note: "" },
  { id: "lr-006", employee_name: "K. de Boer",   leave_type: "parental",start_date: "2026-05-01",end_date: "2026-07-31",days_requested: 65, status: "approved",     lena_auto_approved: false, employee_note: "" },
];

function RequestRow({ req, onApprove, onReject, active }: {
  req: any; onApprove: () => void; onReject: () => void; active: boolean;
}) {
  const initials = req.employee_name?.split(" ").map((n: string) => n[0]).join("").slice(0, 2) ?? "?";
  const s = STATUS_LABELS[req.status] ?? { label: req.status, cls: "badge-draft" };

  return (
    <div style={{
      display: "flex", alignItems: "center", gap: 12,
      padding: "14px 20px",
      background: active ? "rgba(232,97,26,0.08)" : "transparent",
      borderBottom: "1px solid var(--border)",
      transition: "background 0.15s",
    }}>
      <div style={{
        width: 36, height: 36, borderRadius: "50%", background: "var(--plum-mid)",
        display: "flex", alignItems: "center", justifyContent: "center",
        fontSize: 12, fontWeight: 600, flexShrink: 0,
      }}>{initials}</div>

      <div style={{ flex: "0 0 160px" }}>
        <p style={{ fontSize: 13, fontWeight: 500 }}>{req.employee_name}</p>
        <p style={{ fontSize: 11, color: "var(--text-secondary)" }}>
          {LEAVE_TYPE_LABELS[req.leave_type] ?? req.leave_type}
        </p>
      </div>

      <div style={{ flex: "0 0 180px" }}>
        <p style={{ fontSize: 12 }}>{req.start_date} – {req.end_date}</p>
        <p style={{ fontSize: 11, color: "var(--text-secondary)" }}>{req.days_requested} dag{req.days_requested !== 1 ? "en" : ""}</p>
      </div>

      <div style={{ flex: 1, fontSize: 11, color: "var(--text-secondary)", fontStyle: req.employee_note ? "normal" : "italic" }}>
        {req.employee_note || "—"}
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
        {req.lena_auto_approved && <span className="badge badge-ai">LENA</span>}
        <span className={`badge ${s.cls}`}>{s.label}</span>
      </div>

      {req.status === "submitted" && (
        <div style={{ display: "flex", gap: 6, flexShrink: 0 }}>
          <button
            onClick={onApprove}
            title="Goedkeuren"
            style={{
              width: 30, height: 30, borderRadius: "50%",
              background: "rgba(26,232,160,0.15)", border: "1px solid rgba(26,232,160,0.3)",
              color: "#1AE8A0", cursor: "pointer", display: "flex",
              alignItems: "center", justifyContent: "center",
            }}
          ><CheckCircle size={14} /></button>
          <button
            onClick={onReject}
            title="Afwijzen"
            style={{
              width: 30, height: 30, borderRadius: "50%",
              background: "rgba(255,107,107,0.12)", border: "1px solid rgba(255,107,107,0.25)",
              color: "#FF6B6B", cursor: "pointer", display: "flex",
              alignItems: "center", justifyContent: "center",
            }}
          ><XCircle size={14} /></button>
        </div>
      )}
      {req.status !== "submitted" && <div style={{ width: 66 }} />}
    </div>
  );
}

export default function LeavePage() {
  const [filter, setFilter] = useState<Status>("all");
  const [search, setSearch] = useState("");
  const qc = useQueryClient();

  // Live updates — invalidates cache whenever a leave_requests row changes in Supabase
  useLeaveRealtime();

  const { data, isLoading } = useQuery({
    queryKey: ["leave", "all"],
    queryFn: () => leaveApi.listRequests({ page_size: "50" }),
  });

  const approveMut = useMutation({
    mutationFn: (id: string) => leaveApi.approveRequest(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["leave"] }),
  });

  const rejectMut = useMutation({
    mutationFn: (id: string) => leaveApi.rejectRequest(id, "Afgewezen door HR"),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["leave"] }),
  });

  const rows: any[] = data?.results ?? MOCK;
  const filtered = rows
    .filter(r => filter === "all" || r.status === filter)
    .filter(r => !search || r.employee_name?.toLowerCase().includes(search.toLowerCase()));

  const counts = {
    all: rows.length,
    submitted: rows.filter(r => r.status === "submitted").length,
    lena_reviewed: rows.filter(r => r.status === "lena_reviewed").length,
    approved: rows.filter(r => r.status === "approved").length,
    rejected: rows.filter(r => r.status === "rejected").length,
  };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: 22, fontFamily: "Syne, sans-serif", marginBottom: 4 }}>Verlof & verzuim</h1>
          <p style={{ fontSize: 13, color: "var(--text-secondary)" }}>
            {counts.submitted} verzoeken wachten op beoordeling · LENA verwerkt automatisch binnen beleid
          </p>
        </div>
        <button className="btn-primary">+ Verlof registreren</button>
      </div>

      {/* Filter tabs */}
      <div style={{ display: "flex", gap: 4, marginBottom: 20 }}>
        {(["all", "submitted", "lena_reviewed", "approved", "rejected"] as Status[]).map(s => (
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
            {s === "all" ? "Alle" : s === "submitted" ? "Ingediend" : s === "lena_reviewed" ? "LENA review" : s === "approved" ? "Goedgekeurd" : "Afgewezen"}
            {" "}
            <span style={{ fontSize: 10, opacity: 0.8 }}>({counts[s]})</span>
          </button>
        ))}
        <div style={{ marginLeft: "auto", position: "relative" }}>
          <Search size={13} style={{ position: "absolute", left: 10, top: "50%", transform: "translateY(-50%)", color: "var(--text-tertiary)" }} />
          <input
            className="hrm-input"
            placeholder="Zoek medewerker…"
            value={search}
            onChange={e => setSearch(e.target.value)}
            style={{ paddingLeft: 30, width: 200, fontSize: 12 }}
          />
        </div>
      </div>

      {/* Table */}
      <div className="hrm-card" style={{ padding: 0, overflow: "hidden" }}>
        {/* Header */}
        <div style={{
          display: "flex", alignItems: "center", gap: 12, padding: "10px 20px",
          borderBottom: "1px solid var(--border)",
          fontSize: 10, textTransform: "uppercase", letterSpacing: "1px",
          color: "var(--text-tertiary)",
        }}>
          <div style={{ flex: "0 0 36px" }} />
          <div style={{ flex: "0 0 160px" }}>Medewerker</div>
          <div style={{ flex: "0 0 180px" }}>Periode</div>
          <div style={{ flex: 1 }}>Opmerking</div>
          <div style={{ flex: "0 0 120px" }}>Status</div>
          <div style={{ flex: "0 0 66px" }}>Actie</div>
        </div>

        {isLoading ? (
          <div style={{ padding: 40, textAlign: "center", color: "var(--text-secondary)" }}>
            <Clock size={24} style={{ marginBottom: 8 }} />
            <p style={{ fontSize: 13 }}>Laden…</p>
          </div>
        ) : filtered.length === 0 ? (
          <div style={{ padding: 40, textAlign: "center", color: "var(--text-secondary)", fontSize: 13 }}>
            Geen verlofverzoeken gevonden.
          </div>
        ) : (
          filtered.map(req => (
            <RequestRow
              key={req.id}
              req={req}
              active={approveMut.isPending || rejectMut.isPending}
              onApprove={() => approveMut.mutate(req.id)}
              onReject={() => rejectMut.mutate(req.id)}
            />
          ))
        )}
      </div>
    </div>
  );
}
