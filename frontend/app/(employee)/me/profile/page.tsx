"use client";

import { User, Mail, Phone, MapPin, Briefcase, Calendar, CreditCard } from "lucide-react";

const PROFILE = {
  first_name: "Marieke",
  last_name:  "van Dijk",
  email:      "m.vandijk@bedrijf.nl",
  phone:      "+31 6 12345678",
  job_title:  "Senior Backend Engineer",
  department: "Engineering",
  start_date: "2022-03-01",
  manager:    "Pieter van Berg",
  location:   "Amsterdam",
};

const PAYSLIPS = [
  { period: "Maart 2026",    gross: 5200, net: 3540, date: "2026-03-28" },
  { period: "Februari 2026", gross: 5200, net: 3540, date: "2026-02-28" },
  { period: "Januari 2026",  gross: 5200, net: 3540, date: "2026-01-31" },
];

function Field({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 12, padding: "12px 0", borderBottom: "1px solid var(--border)" }}>
      <div style={{ color: "var(--text-tertiary)", flexShrink: 0 }}>{icon}</div>
      <div>
        <p style={{ fontSize: 10, color: "var(--text-tertiary)", textTransform: "uppercase", letterSpacing: 1, marginBottom: 2 }}>{label}</p>
        <p style={{ fontSize: 13 }}>{value}</p>
      </div>
    </div>
  );
}

export default function ProfilePage() {
  return (
    <div>
      <h1 style={{ fontSize: 22, fontFamily: "Syne, sans-serif", marginBottom: 24 }}>Mijn profiel</h1>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
        {/* Personal info */}
        <div className="hrm-card">
          <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 20 }}>
            <div style={{
              width: 56, height: 56, borderRadius: "50%", background: "var(--orange)",
              display: "flex", alignItems: "center", justifyContent: "center",
              fontSize: 18, fontWeight: 700,
            }}>MV</div>
            <div>
              <p style={{ fontSize: 17, fontFamily: "Syne, sans-serif", fontWeight: 700 }}>
                {PROFILE.first_name} {PROFILE.last_name}
              </p>
              <p style={{ fontSize: 12, color: "var(--text-secondary)" }}>{PROFILE.job_title}</p>
            </div>
          </div>

          <Field icon={<Mail size={15} />}     label="E-mail"      value={PROFILE.email} />
          <Field icon={<Phone size={15} />}    label="Telefoon"    value={PROFILE.phone} />
          <Field icon={<MapPin size={15} />}   label="Locatie"     value={PROFILE.location} />
          <Field icon={<Briefcase size={15} />}label="Functie"     value={PROFILE.job_title} />
          <Field icon={<User size={15} />}     label="Afdeling"    value={PROFILE.department} />
          <Field icon={<User size={15} />}     label="Manager"     value={PROFILE.manager} />
          <Field icon={<Calendar size={15} />} label="In dienst"   value={new Date(PROFILE.start_date).toLocaleDateString("nl-NL", { day: "numeric", month: "long", year: "numeric" })} />

          <button className="btn-ghost" style={{ marginTop: 16, fontSize: 12 }}>
            Profiel bewerken
          </button>
        </div>

        {/* Payslips */}
        <div>
          <div className="hrm-card" style={{ marginBottom: 16 }}>
            <h3 style={{ fontSize: 14, fontFamily: "Syne, sans-serif", marginBottom: 14 }}>
              Salarisstroken
            </h3>
            {PAYSLIPS.map((p, i) => (
              <div key={p.period} style={{
                display: "flex", alignItems: "center", gap: 10,
                padding: "11px 0",
                borderBottom: i < PAYSLIPS.length - 1 ? "1px solid var(--border)" : "none",
              }}>
                <div style={{
                  width: 34, height: 34, borderRadius: 8,
                  background: "rgba(107,184,255,0.15)",
                  display: "flex", alignItems: "center", justifyContent: "center",
                  flexShrink: 0,
                }}>
                  <CreditCard size={14} color="#6BB8FF" />
                </div>
                <div style={{ flex: 1 }}>
                  <p style={{ fontSize: 12, fontWeight: 500 }}>{p.period}</p>
                  <p style={{ fontSize: 10, color: "var(--text-secondary)" }}>
                    Bruto € {p.gross.toLocaleString("nl-NL")} · Netto € {p.net.toLocaleString("nl-NL")}
                  </p>
                </div>
                <button style={{
                  fontSize: 11, padding: "4px 12px", borderRadius: 20,
                  background: "rgba(255,255,255,0.07)", border: "1px solid var(--border)",
                  color: "var(--text-secondary)", cursor: "pointer",
                }}>
                  PDF
                </button>
              </div>
            ))}
          </div>

          {/* Quick links */}
          <div className="hrm-card">
            <h3 style={{ fontSize: 14, fontFamily: "Syne, sans-serif", marginBottom: 14 }}>
              Snelle links
            </h3>
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {[
                { label: "Wachtwoord wijzigen",   href: "#" },
                { label: "Bankgegevens bijwerken", href: "#" },
                { label: "Noodcontact bewerken",   href: "#" },
                { label: "Privacyverklaring",      href: "#" },
              ].map(link => (
                <a
                  key={link.label}
                  href={link.href}
                  style={{
                    fontSize: 13, color: "var(--orange)", textDecoration: "none",
                    padding: "6px 0", borderBottom: "1px solid var(--border)",
                  }}
                >
                  {link.label} →
                </a>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
