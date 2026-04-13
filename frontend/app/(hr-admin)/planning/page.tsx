"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { planningApi } from "@/lib/api";
import { usePlanningRealtime } from "@/lib/realtime";
import { ChevronLeft, ChevronRight, Calendar } from "lucide-react";
import { addDays, format, startOfWeek } from "date-fns";
import { nl } from "date-fns/locale";

const SLOT_TYPES: Record<string, { label: string; bg: string; color: string }> = {
  office:      { label: "Kantoor", bg: "rgba(26,232,160,0.2)",  color: "#1AE8A0" },
  remote:      { label: "Thuis",   bg: "rgba(26,122,232,0.2)",  color: "#6BB8FF" },
  leave:       { label: "Verlof",  bg: "rgba(232,97,26,0.2)",   color: "#F07840" },
  unavailable: { label: "Vrij",    bg: "rgba(255,255,255,0.06)", color: "var(--text-secondary)" },
  partial:     { label: "Deels",   bg: "rgba(232,200,26,0.2)",  color: "#E8C81A" },
};

const MOCK_EMPLOYEES = [
  { id: "emp-001", name: "M. van Dijk",  dept: "Engineering", slots: { 0: "office", 1: "office", 2: "remote", 3: "office", 4: "office" } },
  { id: "emp-002", name: "J. Bakker",    dept: "Engineering", slots: { 0: "remote", 1: "remote", 2: "office", 3: "leave",  4: "leave" } },
  { id: "emp-003", name: "R. Linden",    dept: "Engineering", slots: { 0: "office", 1: "partial", 2: "office", 3: "remote", 4: "office" } },
  { id: "emp-004", name: "A. Koops",     dept: "Support",     slots: { 0: "unavailable", 1: "office", 2: "office", 3: "office", 4: "remote" } },
  { id: "emp-005", name: "S. Pieters",   dept: "Support",     slots: { 0: "office", 1: "office", 2: "leave", 3: "leave", 4: "leave" } },
  { id: "emp-006", name: "K. de Boer",   dept: "Product",     slots: { 0: "remote", 1: "office", 2: "remote", 3: "remote", 4: "office" } },
  { id: "emp-007", name: "T. Janssen",   dept: "Product",     slots: { 0: "office", 1: "partial", 2: "office", 3: "office", 4: "remote" } },
  { id: "emp-008", name: "L. Smit",      dept: "Sales",       slots: { 0: "office", 1: "remote", 2: "office", 3: "partial", 4: "office" } },
];

const DEPARTMENTS = ["Alle", "Engineering", "Support", "Product", "Sales"];

function CoverageBar({ day, employees }: { day: number; employees: typeof MOCK_EMPLOYEES }) {
  const onsite = employees.filter(e => e.slots[day as 0|1|2|3|4] === "office" || e.slots[day as 0|1|2|3|4] === "partial").length;
  const pct = Math.round((onsite / employees.length) * 100);
  const color = pct >= 70 ? "#1AE8A0" : pct >= 50 ? "#E8C81A" : "#FF6B6B";
  return (
    <div style={{ textAlign: "center" }}>
      <div style={{ fontSize: 12, fontWeight: 700, fontFamily: "Syne, sans-serif", color }}>{pct}%</div>
      <div style={{ height: 3, background: "rgba(255,255,255,0.1)", borderRadius: 2, marginTop: 3 }}>
        <div style={{ width: `${pct}%`, height: "100%", borderRadius: 2, background: color }} />
      </div>
    </div>
  );
}

export default function PlanningPage() {
  const [weekOffset, setWeekOffset] = useState(0);
  const [dept, setDept] = useState("Alle");

  // Live updates — re-fetches planning slots whenever Supabase notifies of a change
  usePlanningRealtime();

  const weekStart = startOfWeek(addDays(new Date(), weekOffset * 7), { weekStartsOn: 1 });
  const days = Array.from({ length: 5 }, (_, i) => addDays(weekStart, i));

  const employees = dept === "Alle" ? MOCK_EMPLOYEES : MOCK_EMPLOYEES.filter(e => e.dept === dept);

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: 22, fontFamily: "Syne, sans-serif", marginBottom: 4 }}>Planning</h1>
          <p style={{ fontSize: 13, color: "var(--text-secondary)" }}>
            Teamaanwezigheid · PLEX optimaliseert automatisch op maandag
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button className="btn-ghost" style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12 }}>
            <Calendar size={13} /> PLEX rapport
          </button>
          <button className="btn-primary">+ Dienst plannen</button>
        </div>
      </div>

      {/* Controls */}
      <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 20 }}>
        {/* Week nav */}
        <div style={{
          display: "flex", alignItems: "center", gap: 0,
          background: "rgba(255,255,255,0.07)", borderRadius: 8, overflow: "hidden",
          border: "1px solid var(--border)",
        }}>
          <button
            onClick={() => setWeekOffset(w => w - 1)}
            style={{ padding: "8px 12px", background: "none", border: "none", color: "var(--text-secondary)", cursor: "pointer" }}
          ><ChevronLeft size={14} /></button>
          <div style={{ padding: "0 16px", fontSize: 13, fontWeight: 500 }}>
            {format(weekStart, "d MMM", { locale: nl })} – {format(days[4], "d MMM yyyy", { locale: nl })}
          </div>
          <button
            onClick={() => setWeekOffset(w => w + 1)}
            style={{ padding: "8px 12px", background: "none", border: "none", color: "var(--text-secondary)", cursor: "pointer" }}
          ><ChevronRight size={14} /></button>
        </div>

        <button
          onClick={() => setWeekOffset(0)}
          style={{
            padding: "8px 14px", fontSize: 12, background: weekOffset === 0 ? "var(--orange)" : "rgba(255,255,255,0.07)",
            border: "1px solid var(--border)", borderRadius: 8,
            color: weekOffset === 0 ? "#fff" : "var(--text-secondary)", cursor: "pointer",
          }}
        >Deze week</button>

        {/* Dept filter */}
        <div style={{ marginLeft: "auto", display: "flex", gap: 4 }}>
          {DEPARTMENTS.map(d => (
            <button
              key={d}
              onClick={() => setDept(d)}
              style={{
                padding: "6px 12px", borderRadius: 20, fontSize: 11, border: "none", cursor: "pointer",
                background: dept === d ? "var(--orange)" : "rgba(255,255,255,0.07)",
                color: dept === d ? "#fff" : "var(--text-secondary)",
              }}
            >{d}</button>
          ))}
        </div>
      </div>

      {/* Grid */}
      <div className="hrm-card" style={{ padding: 0, overflow: "hidden" }}>
        {/* Column headers */}
        <div style={{
          display: "grid",
          gridTemplateColumns: "160px repeat(5,1fr)",
          borderBottom: "1px solid var(--border)",
          padding: "0 20px",
        }}>
          <div style={{ padding: "12px 0", fontSize: 10, textTransform: "uppercase", letterSpacing: 1, color: "var(--text-tertiary)" }}>
            Medewerker
          </div>
          {days.map((day, i) => (
            <div key={i} style={{ padding: "12px 8px", textAlign: "center" }}>
              <p style={{ fontSize: 11, color: "var(--text-secondary)" }}>
                {format(day, "EEE", { locale: nl })}
              </p>
              <p style={{ fontSize: 13, fontWeight: 600, fontFamily: "Syne, sans-serif" }}>
                {format(day, "d")}
              </p>
            </div>
          ))}
        </div>

        {/* Coverage row */}
        <div style={{
          display: "grid", gridTemplateColumns: "160px repeat(5,1fr)",
          padding: "8px 20px", background: "rgba(255,255,255,0.03)",
          borderBottom: "1px solid var(--border)",
        }}>
          <div style={{ fontSize: 9, textTransform: "uppercase", letterSpacing: 1, color: "var(--text-tertiary)", display: "flex", alignItems: "center" }}>
            Bezetting
          </div>
          {days.map((_, i) => (
            <div key={i} style={{ padding: "0 8px" }}>
              <CoverageBar day={i} employees={employees} />
            </div>
          ))}
        </div>

        {/* Employee rows */}
        {employees.map((emp, rowIdx) => (
          <div
            key={emp.id}
            style={{
              display: "grid", gridTemplateColumns: "160px repeat(5,1fr)",
              padding: "8px 20px",
              borderBottom: rowIdx < employees.length - 1 ? "1px solid var(--border)" : "none",
              alignItems: "center",
            }}
          >
            <div>
              <p style={{ fontSize: 12, fontWeight: 500 }}>{emp.name}</p>
              <p style={{ fontSize: 10, color: "var(--text-secondary)" }}>{emp.dept}</p>
            </div>
            {Array.from({ length: 5 }, (_, i) => {
              const slotKey = emp.slots[i as 0|1|2|3|4] ?? "unavailable";
              const slot = SLOT_TYPES[slotKey];
              return (
                <div key={i} style={{ padding: "0 8px" }}>
                  <div style={{
                    height: 30, borderRadius: 6,
                    background: slot.bg, color: slot.color,
                    display: "flex", alignItems: "center", justifyContent: "center",
                    fontSize: 10, fontWeight: 500, cursor: "pointer",
                    transition: "opacity 0.15s",
                  }}>
                    {slot.label}
                  </div>
                </div>
              );
            })}
          </div>
        ))}
      </div>

      {/* Legend */}
      <div style={{ display: "flex", gap: 16, marginTop: 12, flexWrap: "wrap" }}>
        {Object.entries(SLOT_TYPES).map(([key, s]) => (
          <div key={key} style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <div style={{ width: 10, height: 10, borderRadius: 3, background: s.bg }} />
            <span style={{ fontSize: 11, color: "var(--text-secondary)" }}>{s.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
