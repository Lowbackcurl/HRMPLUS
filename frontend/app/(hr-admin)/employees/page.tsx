"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { employeeApi } from "@/lib/api";
import { Search, Users, UserPlus, ChevronRight } from "lucide-react";

const DEPT_COLORS: Record<string, string> = {
  Engineering: "#6BB8FF",
  Support:     "#1AE8A0",
  Product:     "#9B6FE8",
  Sales:       "#E8C81A",
  HR:          "#E81A6B",
  Finance:     "#F07840",
};

const MOCK_EMPLOYEES: any[] = [
  { id: "emp-001", first_name: "Marieke",  last_name: "van Dijk",   job_title: "Senior Engineer",      department: "Engineering", status: "active",    start_date: "2022-03-01" },
  { id: "emp-002", first_name: "Joost",    last_name: "Bakker",     job_title: "Backend Engineer",     department: "Engineering", status: "active",    start_date: "2023-06-15" },
  { id: "emp-003", first_name: "Roos",     last_name: "Linden",     job_title: "Support Specialist",   department: "Support",     status: "active",    start_date: "2021-01-10" },
  { id: "emp-004", first_name: "Arjan",    last_name: "Koops",      job_title: "Customer Success",     department: "Support",     status: "active",    start_date: "2023-09-01" },
  { id: "emp-005", first_name: "Sofie",    last_name: "Pieters",    job_title: "Product Manager",      department: "Product",     status: "active",    start_date: "2020-11-01" },
  { id: "emp-006", first_name: "Kim",      last_name: "de Boer",    job_title: "UX Designer",          department: "Product",     status: "active",    start_date: "2024-02-01" },
  { id: "emp-007", first_name: "Thomas",   last_name: "Janssen",    job_title: "Sales Executive",      department: "Sales",       status: "active",    start_date: "2022-07-01" },
  { id: "emp-008", first_name: "Lisa",     last_name: "Smit",       job_title: "Account Manager",      department: "Sales",       status: "active",    start_date: "2023-04-01" },
  { id: "emp-009", first_name: "Pieter",   last_name: "van Berg",   job_title: "HR Advisor",           department: "HR",          status: "active",    start_date: "2019-05-01" },
  { id: "emp-010", first_name: "Anna",     last_name: "Molenaar",   job_title: "Junior Engineer",      department: "Engineering", status: "onboarding",start_date: "2026-04-01" },
];

export default function EmployeesPage() {
  const [search, setSearch] = useState("");
  const [deptFilter, setDeptFilter] = useState("Alle");
  const [statusFilter, setStatusFilter] = useState("all");

  const { data } = useQuery({
    queryKey: ["employees"],
    queryFn: () => employeeApi.list({ page_size: "200" }),
  });

  const employees: any[] = data?.results ?? MOCK_EMPLOYEES;
  const depts = ["Alle", ...Array.from(new Set(employees.map(e => e.department).filter(Boolean)))];

  const filtered = employees
    .filter(e => deptFilter === "Alle" || e.department === deptFilter)
    .filter(e => statusFilter === "all" || e.status === statusFilter)
    .filter(e => !search || `${e.first_name} ${e.last_name}`.toLowerCase().includes(search.toLowerCase())
      || e.job_title?.toLowerCase().includes(search.toLowerCase()));

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: 22, fontFamily: "Syne, sans-serif", marginBottom: 4 }}>Medewerkers</h1>
          <p style={{ fontSize: 13, color: "var(--text-secondary)" }}>
            {employees.filter(e => e.status === "active").length} actief ·{" "}
            {employees.filter(e => e.status === "onboarding").length} in onboarding
          </p>
        </div>
        <button className="btn-primary" style={{ display: "flex", alignItems: "center", gap: 6 }}>
          <UserPlus size={14} /> Medewerker toevoegen
        </button>
      </div>

      {/* Dept stats */}
      <div style={{ display: "flex", gap: 10, marginBottom: 20, overflowX: "auto", paddingBottom: 4 }}>
        {depts.filter(d => d !== "Alle").map(d => {
          const count = employees.filter(e => e.department === d && e.status === "active").length;
          const color = DEPT_COLORS[d] ?? "#6BB8FF";
          return (
            <div
              key={d}
              className="hrm-card"
              onClick={() => setDeptFilter(deptFilter === d ? "Alle" : d)}
              style={{
                flex: "0 0 auto", cursor: "pointer", padding: "10px 16px",
                border: deptFilter === d ? `1px solid ${color}` : "1px solid var(--border)",
                display: "flex", alignItems: "center", gap: 10,
              }}
            >
              <div style={{ width: 8, height: 8, borderRadius: "50%", background: color }} />
              <span style={{ fontSize: 12 }}>{d}</span>
              <span style={{
                fontSize: 11, background: "rgba(255,255,255,0.08)",
                padding: "1px 7px", borderRadius: 20, fontFamily: "Syne, sans-serif", fontWeight: 700,
              }}>{count}</span>
            </div>
          );
        })}
      </div>

      {/* Search & filters */}
      <div style={{ display: "flex", gap: 10, marginBottom: 16 }}>
        <div style={{ position: "relative", flex: 1, maxWidth: 300 }}>
          <Search size={13} style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--text-tertiary)" }} />
          <input
            className="hrm-input"
            placeholder="Zoek naam of functie…"
            value={search}
            onChange={e => setSearch(e.target.value)}
            style={{ paddingLeft: 32, fontSize: 13 }}
          />
        </div>
        <div style={{ display: "flex", gap: 4 }}>
          {["all", "active", "onboarding"].map(s => (
            <button
              key={s}
              onClick={() => setStatusFilter(s)}
              style={{
                padding: "6px 14px", borderRadius: 20, fontSize: 12, border: "none", cursor: "pointer",
                background: statusFilter === s ? "var(--orange)" : "rgba(255,255,255,0.07)",
                color: statusFilter === s ? "#fff" : "var(--text-secondary)",
              }}
            >
              {s === "all" ? "Alle" : s === "active" ? "Actief" : "Onboarding"}
            </button>
          ))}
        </div>
        <div style={{ marginLeft: "auto", fontSize: 12, color: "var(--text-secondary)", display: "flex", alignItems: "center", gap: 4 }}>
          <Users size={13} /> {filtered.length} resultaten
        </div>
      </div>

      {/* Table */}
      <div className="hrm-card" style={{ padding: 0, overflow: "hidden" }}>
        <div style={{
          display: "grid", gridTemplateColumns: "40px 1fr 1fr 120px 100px 90px",
          padding: "10px 20px", borderBottom: "1px solid var(--border)",
          fontSize: 10, textTransform: "uppercase", letterSpacing: 1, color: "var(--text-tertiary)",
        }}>
          <div />
          <div>Naam</div>
          <div>Functie</div>
          <div>Afdeling</div>
          <div>In dienst</div>
          <div>Status</div>
        </div>

        {filtered.map((emp, i) => {
          const initials = `${emp.first_name?.[0] ?? ""}${emp.last_name?.[0] ?? ""}`;
          const color = DEPT_COLORS[emp.department] ?? "#6BB8FF";

          return (
            <div
              key={emp.id}
              style={{
                display: "grid", gridTemplateColumns: "40px 1fr 1fr 120px 100px 90px",
                alignItems: "center", padding: "12px 20px",
                borderBottom: i < filtered.length - 1 ? "1px solid var(--border)" : "none",
                cursor: "pointer", transition: "background 0.15s",
              }}
              onMouseEnter={e => (e.currentTarget.style.background = "rgba(255,255,255,0.04)")}
              onMouseLeave={e => (e.currentTarget.style.background = "transparent")}
            >
              <div style={{
                width: 30, height: 30, borderRadius: "50%",
                background: `${color}33`, color, border: `1px solid ${color}44`,
                display: "flex", alignItems: "center", justifyContent: "center",
                fontSize: 11, fontWeight: 600,
              }}>{initials}</div>

              <div>
                <p style={{ fontSize: 13, fontWeight: 500 }}>{emp.first_name} {emp.last_name}</p>
                <p style={{ fontSize: 10, color: "var(--text-secondary)" }}>{emp.email ?? "—"}</p>
              </div>

              <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>{emp.job_title ?? "—"}</div>

              <div>
                {emp.department && (
                  <span style={{
                    fontSize: 10, padding: "2px 8px", borderRadius: 20,
                    background: `${color}20`, color,
                  }}>{emp.department}</span>
                )}
              </div>

              <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                {emp.start_date ? new Date(emp.start_date).toLocaleDateString("nl-NL", { month: "short", year: "numeric" }) : "—"}
              </div>

              <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                <span className={`badge ${emp.status === "active" ? "badge-approved" : emp.status === "onboarding" ? "badge-pending" : "badge-draft"}`}>
                  {emp.status === "active" ? "Actief" : emp.status === "onboarding" ? "Onboarding" : emp.status}
                </span>
                <ChevronRight size={12} color="var(--text-tertiary)" />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
