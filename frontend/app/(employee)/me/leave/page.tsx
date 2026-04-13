"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { leaveApi } from "@/lib/api";
import { leaveSchema, type LeaveForm } from "@/lib/schemas/leave";
import { CheckCircle, Clock, XCircle, PlusCircle } from "lucide-react";

const LEAVE_TYPES = [
  { value: "annual",   label: "Jaarlijks verlof" },
  { value: "sick",     label: "Ziekteverlof" },
  { value: "parental", label: "Ouderschapsverlof" },
  { value: "special",  label: "Bijzonder verlof" },
  { value: "unpaid",   label: "Onbetaald verlof" },
];

const BALANCES = [
  { code: "annual", label: "Jaarlijks verlof", remaining: 15, entitled: 25 },
  { code: "sick",   label: "Ziekteverlof",     remaining: 9,  entitled: 10 },
];

const MY_REQUESTS: any[] = [
  { id: "lr-001", leave_type: "annual", start_date: "2026-04-14", end_date: "2026-04-18", days_requested: 5, status: "submitted", lena_auto_approved: false },
  { id: "lr-002", leave_type: "annual", start_date: "2026-02-10", end_date: "2026-02-14", days_requested: 5, status: "approved",  lena_auto_approved: true },
  { id: "lr-003", leave_type: "sick",   start_date: "2026-01-08", end_date: "2026-01-08", days_requested: 1, status: "approved",  lena_auto_approved: true },
];

const STATUS_LABELS: Record<string, { label: string; icon: React.ReactNode; color: string }> = {
  submitted:     { label: "In behandeling", icon: <Clock size={12} />,        color: "#E8C81A" },
  lena_reviewed: { label: "LENA beoordeeld",icon: <Clock size={12} />,        color: "#6BB8FF" },
  approved:      { label: "Goedgekeurd",    icon: <CheckCircle size={12} />,  color: "#1AE8A0" },
  rejected:      { label: "Afgewezen",      icon: <XCircle size={12} />,      color: "#FF6B6B" },
};

export default function MyLeavePage() {
  const [showForm, setShowForm] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const qc = useQueryClient();

  const { register, handleSubmit, watch, formState: { errors }, reset } = useForm<LeaveForm>({
    resolver: zodResolver(leaveSchema),
  });

  const startDate = watch("start_date");
  const endDate = watch("end_date");
  const daysRequested = startDate && endDate
    ? Math.max(0, Math.round((new Date(endDate).getTime() - new Date(startDate).getTime()) / 86400000) + 1)
    : 0;

  const submitMut = useMutation({
    mutationFn: (data: LeaveForm) => leaveApi.createRequest({
      ...data,
      days_requested: daysRequested,
    }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["leave", "my"] });
      setSubmitted(true);
      reset();
      setTimeout(() => { setSubmitted(false); setShowForm(false); }, 2000);
    },
  });

  const LEAVE_TYPE_LABELS: Record<string, string> = Object.fromEntries(LEAVE_TYPES.map(lt => [lt.value, lt.label]));

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: 22, fontFamily: "Syne, sans-serif", marginBottom: 4 }}>Mijn verlof</h1>
          <p style={{ fontSize: 13, color: "var(--text-secondary)" }}>
            LENA verwerkt je aanvraag automatisch binnen beleid
          </p>
        </div>
        <button
          className="btn-primary"
          onClick={() => setShowForm(!showForm)}
          style={{ display: "flex", alignItems: "center", gap: 6 }}
        >
          <PlusCircle size={14} />
          Verlof aanvragen
        </button>
      </div>

      {/* Balances */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(2,1fr)", gap: 12, marginBottom: 24 }}>
        {BALANCES.map(b => (
          <div key={b.code} className="hrm-card">
            <p style={{ fontSize: 11, color: "var(--text-secondary)", marginBottom: 8 }}>{b.label}</p>
            <div style={{ display: "flex", alignItems: "baseline", gap: 6, marginBottom: 8 }}>
              <span style={{
                fontSize: 36, fontFamily: "Syne, sans-serif", fontWeight: 700,
                color: b.remaining > 5 ? "#1AE8A0" : "#E8C81A",
              }}>{b.remaining}</span>
              <span style={{ fontSize: 14, color: "var(--text-secondary)" }}>/ {b.entitled} dagen</span>
            </div>
            <div style={{ height: 5, background: "rgba(255,255,255,0.08)", borderRadius: 3 }}>
              <div style={{
                width: `${(b.remaining / b.entitled) * 100}%`,
                height: "100%", borderRadius: 3,
                background: b.remaining > 5 ? "#1AE8A0" : "#E8C81A",
              }} />
            </div>
          </div>
        ))}
      </div>

      {/* Request form */}
      {showForm && (
        <div className="hrm-card" style={{ marginBottom: 24, border: "1px solid var(--orange)" }}>
          <h3 style={{ fontSize: 15, fontFamily: "Syne, sans-serif", marginBottom: 16 }}>
            Nieuwe verlofaanvraag
          </h3>

          {submitted ? (
            <div style={{ textAlign: "center", padding: "20px 0", color: "#1AE8A0" }}>
              <CheckCircle size={32} style={{ marginBottom: 8 }} />
              <p style={{ fontSize: 14, fontWeight: 600 }}>Aanvraag ingediend!</p>
              <p style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 4 }}>
                LENA verwerkt je aanvraag automatisch.
              </p>
            </div>
          ) : (
            <form onSubmit={handleSubmit(d => submitMut.mutate(d))}>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 16, marginBottom: 16 }}>
                <div>
                  <label style={{ fontSize: 12, color: "var(--text-secondary)", display: "block", marginBottom: 6 }}>
                    Type verlof *
                  </label>
                  <select
                    {...register("leave_type")}
                    className="hrm-input"
                    style={{ cursor: "pointer" }}
                  >
                    <option value="">Kies type…</option>
                    {LEAVE_TYPES.map(lt => (
                      <option key={lt.value} value={lt.value}>{lt.label}</option>
                    ))}
                  </select>
                  {errors.leave_type && <p style={{ fontSize: 11, color: "#F07840", marginTop: 4 }}>{errors.leave_type.message}</p>}
                </div>
                <div>
                  <label style={{ fontSize: 12, color: "var(--text-secondary)", display: "block", marginBottom: 6 }}>
                    Begindatum *
                  </label>
                  <input type="date" {...register("start_date")} className="hrm-input" />
                  {errors.start_date && <p style={{ fontSize: 11, color: "#F07840", marginTop: 4 }}>{errors.start_date.message}</p>}
                </div>
                <div>
                  <label style={{ fontSize: 12, color: "var(--text-secondary)", display: "block", marginBottom: 6 }}>
                    Einddatum *
                  </label>
                  <input type="date" {...register("end_date")} className="hrm-input" min={startDate} />
                  {errors.end_date && <p style={{ fontSize: 11, color: "#F07840", marginTop: 4 }}>{errors.end_date.message}</p>}
                </div>
              </div>

              {daysRequested > 0 && (
                <div style={{
                  background: "rgba(26,122,232,0.1)", borderRadius: 8, padding: "10px 14px",
                  marginBottom: 14, fontSize: 12, color: "#6BB8FF",
                }}>
                  Aangevraagd: <strong>{daysRequested} werkdag{daysRequested !== 1 ? "en" : ""}</strong>
                </div>
              )}

              <div style={{ marginBottom: 16 }}>
                <label style={{ fontSize: 12, color: "var(--text-secondary)", display: "block", marginBottom: 6 }}>
                  Opmerking (optioneel)
                </label>
                <textarea
                  {...register("employee_note")}
                  className="hrm-input"
                  rows={2}
                  placeholder="Reden of extra informatie…"
                  style={{ resize: "vertical" }}
                />
              </div>

              <div style={{ display: "flex", gap: 10 }}>
                <button
                  type="submit"
                  className="btn-primary"
                  disabled={submitMut.isPending}
                >
                  {submitMut.isPending ? "Indienen…" : "Aanvraag indienen →"}
                </button>
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={() => { setShowForm(false); reset(); }}
                >
                  Annuleren
                </button>
              </div>

              {submitMut.isError && (
                <p style={{ fontSize: 12, color: "#F07840", marginTop: 10 }}>
                  Er is een fout opgetreden. Probeer het opnieuw.
                </p>
              )}
            </form>
          )}
        </div>
      )}

      {/* My requests */}
      <h3 style={{ fontSize: 15, fontFamily: "Syne, sans-serif", marginBottom: 12 }}>
        Mijn verlofverzoeken
      </h3>
      <div className="hrm-card" style={{ padding: 0, overflow: "hidden" }}>
        {MY_REQUESTS.map((req, i) => {
          const s = STATUS_LABELS[req.status] ?? { label: req.status, icon: null, color: "var(--text-secondary)" };
          return (
            <div key={req.id} style={{
              display: "flex", alignItems: "center", gap: 12,
              padding: "14px 20px",
              borderBottom: i < MY_REQUESTS.length - 1 ? "1px solid var(--border)" : "none",
            }}>
              <div style={{
                width: 36, height: 36, borderRadius: 8, flexShrink: 0,
                background: "rgba(26,122,232,0.15)",
                display: "flex", alignItems: "center", justifyContent: "center",
              }}>
                <CheckCircle size={16} color="#6BB8FF" />
              </div>
              <div style={{ flex: 1 }}>
                <p style={{ fontSize: 13, fontWeight: 500 }}>
                  {LEAVE_TYPE_LABELS[req.leave_type] ?? req.leave_type}
                </p>
                <p style={{ fontSize: 11, color: "var(--text-secondary)" }}>
                  {req.start_date} – {req.end_date} · {req.days_requested} dag{req.days_requested !== 1 ? "en" : ""}
                </p>
              </div>
              <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: 4 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 5, color: s.color, fontSize: 12 }}>
                  {s.icon} {s.label}
                </div>
                {req.lena_auto_approved && (
                  <span className="badge badge-ai" style={{ fontSize: 9 }}>LENA auto</span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
