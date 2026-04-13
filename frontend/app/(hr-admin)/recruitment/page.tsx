"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { Briefcase, Users, Star, AlertCircle } from "lucide-react";

const STAGES = [
  { id: "applied",    label: "Ingediend",  color: "#6BB8FF" },
  { id: "screening",  label: "Screening",  color: "#E8C81A" },
  { id: "interview",  label: "Interview",  color: "#E8611A" },
  { id: "assessment", label: "Assessment", color: "#9B6FE8" },
  { id: "offer",      label: "Aanbieding", color: "#1AE8A0" },
];

const MOCK_JOBS = [
  { id: "job-001", title: "Senior Backend Engineer", department: "Engineering", status: "open", applications: 12, new_today: 2 },
  { id: "job-002", title: "HR Business Partner",     department: "HR",          status: "open", applications: 8,  new_today: 1 },
  { id: "job-003", title: "Product Designer",         department: "Product",     status: "open", applications: 6,  new_today: 0 },
  { id: "job-004", title: "Customer Success Manager", department: "Sales",       status: "open", applications: 15, new_today: 3 },
];

const MOCK_APPLICATIONS: any[] = [
  { id: "app-001", candidate_name: "Thomas Bakker",   job_title: "Senior Backend Engineer", stage: "interview",  aria_score: 87, aria_recommended_stage: "interview",  red_flags: [],                      green_flags: ["Python expert", "7j ervaring"] },
  { id: "app-002", candidate_name: "Lisa van Dam",    job_title: "Senior Backend Engineer", stage: "screening",  aria_score: 72, aria_recommended_stage: "screening",  red_flags: ["Korte dienstverbanden"], green_flags: ["AWS certified"] },
  { id: "app-003", candidate_name: "Erik Jansen",     job_title: "HR Business Partner",     stage: "applied",    aria_score: 58, aria_recommended_stage: "reject",     red_flags: ["Geen HR certificaat"],  green_flags: [] },
  { id: "app-004", candidate_name: "Sophie Müller",   job_title: "Product Designer",        stage: "assessment", aria_score: 91, aria_recommended_stage: "interview",  red_flags: [],                      green_flags: ["Figma expert", "Portfolio sterk"] },
  { id: "app-005", candidate_name: "Daan Visser",     job_title: "Customer Success Manager",stage: "offer",      aria_score: 83, aria_recommended_stage: "interview",  red_flags: [],                      green_flags: ["10j in CS", "SaaS achtergrond"] },
  { id: "app-006", candidate_name: "Isabelle Smit",   job_title: "Senior Backend Engineer", stage: "applied",    aria_score: 65, aria_recommended_stage: "screening",  red_flags: [],                      green_flags: ["Go kennis"] },
];

function ScoreBar({ score }: { score: number }) {
  const color = score >= 80 ? "#1AE8A0" : score >= 60 ? "#E8C81A" : "#FF6B6B";
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
      <div style={{ flex: 1, height: 4, background: "rgba(255,255,255,0.1)", borderRadius: 2 }}>
        <div style={{ width: `${score}%`, height: "100%", borderRadius: 2, background: color }} />
      </div>
      <span style={{ fontSize: 11, fontFamily: "Syne, sans-serif", fontWeight: 700, color, minWidth: 28 }}>
        {score}
      </span>
    </div>
  );
}

function KanbanCard({ app }: { app: any }) {
  const stage = STAGES.find(s => s.id === app.stage);
  return (
    <div style={{
      background: "rgba(255,255,255,0.07)", borderRadius: 10,
      padding: 12, cursor: "pointer",
      border: "1px solid var(--border)",
      transition: "all 0.15s",
    }}
      onMouseEnter={e => (e.currentTarget.style.background = "rgba(255,255,255,0.12)")}
      onMouseLeave={e => (e.currentTarget.style.background = "rgba(255,255,255,0.07)")}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 8 }}>
        <p style={{ fontSize: 12, fontWeight: 600 }}>{app.candidate_name}</p>
        {app.aria_score != null && (
          <span style={{
            fontSize: 10, fontFamily: "Syne, sans-serif", fontWeight: 700,
            background: "rgba(107,26,232,0.2)", color: "#9B6FE8",
            padding: "1px 6px", borderRadius: 20,
          }}>ARIA {app.aria_score}</span>
        )}
      </div>

      <p style={{ fontSize: 10, color: "var(--text-secondary)", marginBottom: 8 }}>
        {app.job_title}
      </p>

      {app.aria_score != null && <ScoreBar score={app.aria_score} />}

      <div style={{ display: "flex", gap: 4, marginTop: 8, flexWrap: "wrap" }}>
        {(app.green_flags ?? []).slice(0, 2).map((f: string) => (
          <span key={f} style={{
            fontSize: 9, background: "rgba(26,232,160,0.12)", color: "#1AE8A0",
            padding: "1px 6px", borderRadius: 20,
          }}>{f}</span>
        ))}
        {(app.red_flags ?? []).slice(0, 1).map((f: string) => (
          <span key={f} style={{
            fontSize: 9, background: "rgba(255,107,107,0.12)", color: "#FF6B6B",
            padding: "1px 6px", borderRadius: 20,
          }}>{f}</span>
        ))}
      </div>
    </div>
  );
}

export default function RecruitmentPage() {
  const [view, setView] = useState<"kanban" | "list">("kanban");
  const [selectedJob, setSelectedJob] = useState<string | null>(null);

  const apps = selectedJob
    ? MOCK_APPLICATIONS.filter(a => MOCK_JOBS.find(j => j.id === selectedJob)?.title === a.job_title)
    : MOCK_APPLICATIONS;

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: 22, fontFamily: "Syne, sans-serif", marginBottom: 4 }}>Recruitment</h1>
          <p style={{ fontSize: 13, color: "var(--text-secondary)" }}>
            {MOCK_JOBS.length} open vacatures · {MOCK_APPLICATIONS.length} kandidaten · ARIA screent automatisch
          </p>
        </div>
        <button className="btn-primary">+ Vacature aanmaken</button>
      </div>

      {/* Job cards */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 12, marginBottom: 24 }}>
        {MOCK_JOBS.map(job => (
          <div
            key={job.id}
            className="hrm-card"
            onClick={() => setSelectedJob(selectedJob === job.id ? null : job.id)}
            style={{
              cursor: "pointer",
              border: selectedJob === job.id ? "1px solid var(--orange)" : "1px solid var(--border)",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
              <Briefcase size={14} color="var(--orange)" />
              <span className="badge badge-approved">Open</span>
            </div>
            <p style={{ fontSize: 13, fontWeight: 600, marginBottom: 2 }}>{job.title}</p>
            <p style={{ fontSize: 11, color: "var(--text-secondary)", marginBottom: 10 }}>{job.department}</p>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Users size={12} color="var(--text-secondary)" />
              <span style={{ fontSize: 11, color: "var(--text-secondary)" }}>{job.applications} kandidaten</span>
              {job.new_today > 0 && (
                <span style={{
                  fontSize: 9, background: "rgba(232,97,26,0.2)", color: "var(--orange)",
                  padding: "1px 6px", borderRadius: 20, fontWeight: 600,
                }}>+{job.new_today} vandaag</span>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* View toggle */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
        <h3 style={{ fontSize: 15, fontFamily: "Syne, sans-serif" }}>
          Pipeline{selectedJob ? ` · ${MOCK_JOBS.find(j => j.id === selectedJob)?.title}` : ""}
        </h3>
        <div style={{
          display: "flex", background: "rgba(255,255,255,0.06)",
          borderRadius: 8, padding: 3,
        }}>
          {["kanban", "list"].map(v => (
            <button
              key={v}
              onClick={() => setView(v as any)}
              style={{
                padding: "5px 14px", fontSize: 11, fontWeight: 500,
                border: "none", borderRadius: 6, cursor: "pointer",
                background: view === v ? "var(--orange)" : "transparent",
                color: view === v ? "#fff" : "var(--text-secondary)",
              }}
            >
              {v === "kanban" ? "Kanban" : "Lijst"}
            </button>
          ))}
        </div>
      </div>

      {/* Kanban board */}
      {view === "kanban" && (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(5,1fr)", gap: 12 }}>
          {STAGES.map(stage => {
            const stageApps = apps.filter(a => a.stage === stage.id);
            return (
              <div key={stage.id}>
                <div style={{
                  display: "flex", justifyContent: "space-between", alignItems: "center",
                  marginBottom: 10,
                }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                    <div style={{ width: 8, height: 8, borderRadius: "50%", background: stage.color }} />
                    <span style={{ fontSize: 11, fontWeight: 600 }}>{stage.label}</span>
                  </div>
                  <span style={{
                    fontSize: 10, background: "rgba(255,255,255,0.08)",
                    padding: "1px 7px", borderRadius: 20,
                  }}>{stageApps.length}</span>
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {stageApps.map(app => <KanbanCard key={app.id} app={app} />)}
                  {stageApps.length === 0 && (
                    <div style={{
                      padding: "20px 0", textAlign: "center",
                      color: "var(--text-tertiary)", fontSize: 11,
                      border: "1px dashed var(--border)", borderRadius: 10,
                    }}>Leeg</div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* List view */}
      {view === "list" && (
        <div className="hrm-card" style={{ padding: 0, overflow: "hidden" }}>
          {apps.map((app, i) => (
            <div key={app.id} style={{
              display: "flex", alignItems: "center", gap: 12,
              padding: "12px 20px",
              borderBottom: i < apps.length - 1 ? "1px solid var(--border)" : "none",
            }}>
              <div style={{ flex: "0 0 160px" }}>
                <p style={{ fontSize: 13, fontWeight: 500 }}>{app.candidate_name}</p>
              </div>
              <div style={{ flex: 1, fontSize: 12, color: "var(--text-secondary)" }}>{app.job_title}</div>
              <div style={{ flex: "0 0 120px" }}>
                {app.aria_score != null && <ScoreBar score={app.aria_score} />}
              </div>
              <div style={{ flex: "0 0 100px" }}>
                {(() => {
                  const s = STAGES.find(st => st.id === app.stage);
                  return s ? (
                    <span style={{
                      fontSize: 10, padding: "2px 8px", borderRadius: 20, fontWeight: 500,
                      background: `${s.color}22`, color: s.color,
                    }}>{s.label}</span>
                  ) : null;
                })()}
              </div>
              <button className="btn-ghost" style={{ fontSize: 11, padding: "5px 12px" }}>Details</button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
