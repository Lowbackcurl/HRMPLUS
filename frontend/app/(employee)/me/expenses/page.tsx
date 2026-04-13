"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { expenseApi } from "@/lib/api";
import { Upload, CheckCircle, Clock, PlusCircle } from "lucide-react";

const expenseSchema = z.object({
  category_id: z.string().min(1, "Kies een categorie"),
  amount:      z.coerce.number().positive("Bedrag moet groter zijn dan 0"),
  description: z.string().min(3, "Geef een omschrijving"),
  date_incurred: z.string().min(1, "Datum vereist"),
});

type ExpenseForm = z.infer<typeof expenseSchema>;

const CATEGORIES = [
  { id: "cat-travel",    label: "Reiskosten",    icon: "✈️", max: 500 },
  { id: "cat-meals",     label: "Maaltijden",    icon: "🍽️", max: 50  },
  { id: "cat-equipment", label: "Apparatuur",    icon: "🖥️", max: 500 },
  { id: "cat-training",  label: "Opleiding",     icon: "📚", max: 1000 },
  { id: "cat-accomm",    label: "Verblijf",      icon: "🏨", max: 200 },
  { id: "cat-other",     label: "Overig",        icon: "🧾", max: 100 },
];

const MY_CLAIMS: any[] = [
  { id: "cl-001", category: "Reiskosten",  description: "Treinreis Amsterdam-Utrecht", date_incurred: "2026-04-08", amount: 124.00, status: "approved",       felix_auto_approved: true  },
  { id: "cl-002", category: "Maaltijden",  description: "Teamlunch klant",             date_incurred: "2026-04-07", amount: 38.50,  status: "felix_reviewed",  felix_auto_approved: false },
  { id: "cl-003", category: "Reiskosten",  description: "Auto km vergoeding",          date_incurred: "2026-04-05", amount: 67.20,  status: "pending",         felix_auto_approved: false },
];

export default function MyExpensesPage() {
  const [showForm, setShowForm] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const qc = useQueryClient();

  const { register, handleSubmit, watch, formState: { errors }, reset } = useForm<ExpenseForm>({
    resolver: zodResolver(expenseSchema),
  });

  const amount = watch("amount");
  const categoryId = watch("category_id");
  const selectedCat = CATEGORIES.find(c => c.id === categoryId);
  const autoApproveHint = amount <= 75 && selectedCat;

  const submitMut = useMutation({
    mutationFn: (data: ExpenseForm) => expenseApi.createClaim(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["expenses", "my"] });
      setSubmitted(true);
      reset();
      setTimeout(() => { setSubmitted(false); setShowForm(false); }, 2000);
    },
  });

  const totalPending = MY_CLAIMS.filter(c => c.status === "pending" || c.status === "felix_reviewed")
    .reduce((s, c) => s + c.amount, 0);

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: 22, fontFamily: "Syne, sans-serif", marginBottom: 4 }}>Mijn declaraties</h1>
          <p style={{ fontSize: 13, color: "var(--text-secondary)" }}>
            FELIX controleert automatisch op beleid · € {totalPending.toFixed(2)} in behandeling
          </p>
        </div>
        <button
          className="btn-primary"
          onClick={() => setShowForm(!showForm)}
          style={{ display: "flex", alignItems: "center", gap: 6 }}
        >
          <PlusCircle size={14} />
          Declaratie indienen
        </button>
      </div>

      {/* Categories quick-info */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(6,1fr)", gap: 8, marginBottom: 24 }}>
        {CATEGORIES.map(cat => (
          <div key={cat.id} className="hrm-card" style={{ padding: 12, textAlign: "center" }}>
            <div style={{ fontSize: 20, marginBottom: 6 }}>{cat.icon}</div>
            <p style={{ fontSize: 10, color: "var(--text-secondary)", marginBottom: 3 }}>{cat.label}</p>
            <p style={{ fontSize: 10, color: "var(--text-tertiary)" }}>max € {cat.max}</p>
          </div>
        ))}
      </div>

      {/* Form */}
      {showForm && (
        <div className="hrm-card" style={{ marginBottom: 24, border: "1px solid var(--orange)" }}>
          <h3 style={{ fontSize: 15, fontFamily: "Syne, sans-serif", marginBottom: 16 }}>
            Nieuwe declaratie
          </h3>

          {submitted ? (
            <div style={{ textAlign: "center", padding: "20px 0", color: "#1AE8A0" }}>
              <CheckCircle size={32} style={{ marginBottom: 8 }} />
              <p style={{ fontSize: 14, fontWeight: 600 }}>Declaratie ingediend!</p>
              <p style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 4 }}>
                FELIX controleert je aanvraag automatisch.
              </p>
            </div>
          ) : (
            <form onSubmit={handleSubmit(d => submitMut.mutate(d))}>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 16, marginBottom: 16 }}>
                <div>
                  <label style={{ fontSize: 12, color: "var(--text-secondary)", display: "block", marginBottom: 6 }}>
                    Categorie *
                  </label>
                  <select {...register("category_id")} className="hrm-input" style={{ cursor: "pointer" }}>
                    <option value="">Kies categorie…</option>
                    {CATEGORIES.map(c => (
                      <option key={c.id} value={c.id}>{c.icon} {c.label}</option>
                    ))}
                  </select>
                  {errors.category_id && <p style={{ fontSize: 11, color: "#F07840", marginTop: 4 }}>{errors.category_id.message}</p>}
                </div>
                <div>
                  <label style={{ fontSize: 12, color: "var(--text-secondary)", display: "block", marginBottom: 6 }}>
                    Bedrag (€) *
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    {...register("amount")}
                    className="hrm-input"
                    placeholder="0.00"
                  />
                  {errors.amount && <p style={{ fontSize: 11, color: "#F07840", marginTop: 4 }}>{errors.amount.message}</p>}
                </div>
                <div>
                  <label style={{ fontSize: 12, color: "var(--text-secondary)", display: "block", marginBottom: 6 }}>
                    Datum *
                  </label>
                  <input type="date" {...register("date_incurred")} className="hrm-input" />
                  {errors.date_incurred && <p style={{ fontSize: 11, color: "#F07840", marginTop: 4 }}>{errors.date_incurred.message}</p>}
                </div>
              </div>

              <div style={{ marginBottom: 14 }}>
                <label style={{ fontSize: 12, color: "var(--text-secondary)", display: "block", marginBottom: 6 }}>
                  Omschrijving *
                </label>
                <input {...register("description")} className="hrm-input" placeholder="Korte omschrijving van de kosten…" />
                {errors.description && <p style={{ fontSize: 11, color: "#F07840", marginTop: 4 }}>{errors.description.message}</p>}
              </div>

              {/* Receipt upload hint */}
              <div style={{
                border: "2px dashed var(--border)", borderRadius: 10, padding: "16px 20px",
                textAlign: "center", marginBottom: 14, cursor: "pointer",
                transition: "border-color 0.15s",
              }}>
                <Upload size={20} color="var(--text-tertiary)" style={{ marginBottom: 6 }} />
                <p style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                  Klik om bon te uploaden (optioneel — vereist bij &gt; € 75)
                </p>
                <p style={{ fontSize: 10, color: "var(--text-tertiary)", marginTop: 3 }}>
                  JPG, PNG of PDF · max 5 MB
                </p>
              </div>

              {autoApproveHint && (
                <div style={{
                  background: "rgba(26,232,160,0.1)", borderRadius: 8, padding: "10px 14px",
                  marginBottom: 14, fontSize: 12, color: "#1AE8A0",
                }}>
                  ✓ Bedrag ≤ € 75 — FELIX keurt dit waarschijnlijk automatisch goed
                </div>
              )}

              <div style={{ display: "flex", gap: 10 }}>
                <button type="submit" className="btn-primary" disabled={submitMut.isPending}>
                  {submitMut.isPending ? "Indienen…" : "Declaratie indienen →"}
                </button>
                <button type="button" className="btn-ghost" onClick={() => { setShowForm(false); reset(); }}>
                  Annuleren
                </button>
              </div>
            </form>
          )}
        </div>
      )}

      {/* My claims */}
      <h3 style={{ fontSize: 15, fontFamily: "Syne, sans-serif", marginBottom: 12 }}>Mijn declaraties</h3>
      <div className="hrm-card" style={{ padding: 0, overflow: "hidden" }}>
        {MY_CLAIMS.map((claim, i) => (
          <div key={claim.id} style={{
            display: "flex", alignItems: "center", gap: 12, padding: "14px 20px",
            borderBottom: i < MY_CLAIMS.length - 1 ? "1px solid var(--border)" : "none",
          }}>
            <div style={{ fontSize: 20, flexShrink: 0 }}>
              {claim.category === "Reiskosten" ? "✈️" : claim.category === "Maaltijden" ? "🍽️" : "🧾"}
            </div>
            <div style={{ flex: 1 }}>
              <p style={{ fontSize: 13, fontWeight: 500 }}>{claim.description}</p>
              <p style={{ fontSize: 11, color: "var(--text-secondary)" }}>
                {claim.category} · {claim.date_incurred}
              </p>
            </div>
            <p style={{ fontFamily: "Syne, sans-serif", fontWeight: 700, fontSize: 15 }}>
              € {claim.amount.toFixed(2)}
            </p>
            <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: 4 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 5, fontSize: 12 }}>
                {claim.status === "approved" ? (
                  <><CheckCircle size={12} color="#1AE8A0" /><span style={{ color: "#1AE8A0" }}>Goedgekeurd</span></>
                ) : (
                  <><Clock size={12} color="#E8C81A" /><span style={{ color: "#E8C81A" }}>In behandeling</span></>
                )}
              </div>
              {claim.felix_auto_approved && (
                <span className="badge badge-ai" style={{ fontSize: 9 }}>FELIX auto</span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
