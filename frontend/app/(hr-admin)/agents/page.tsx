"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { Zap, Clock, AlertTriangle, CheckCircle, Activity } from "lucide-react";

const AGENT_META: Record<string, { color: string; domain: string; trigger: string }> = {
  aria:  { color: "#E8611A", domain: "Recruitment",    trigger: "CV geüpload" },
  lena:  { color: "#1A7AE8", domain: "Verlof",         trigger: "Verlofverzoek" },
  petra: { color: "#6B1AE8", domain: "Performance",    trigger: "Cyclus geopend" },
  nova:  { color: "#1AE8A0", domain: "Onboarding",     trigger: "Medewerker aangemeld" },
  plex:  { color: "#E8C81A", domain: "Planning",       trigger: "Maandag 07:00 CET" },
  felix: { color: "#1AE8E8", domain: "Declaraties",    trigger: "Bon geüpload" },
  hera:  { color: "#E81A6B", domain: "HR chat",        trigger: "Chatbericht" },
};

const MOCK_LOGS: any[] = [
  { id: "log-001", agent_id: "aria",  trigger: "cv_uploaded",         status: "completed", tokens_used: 1842, duration_ms: 3210, result_summary: "score=87 stage=interview",          created_at: "2026-04-12T08:41:00Z" },
  { id: "log-002", agent_id: "lena",  trigger: "leave_request_submitted", status: "completed", tokens_used: 920, duration_ms: 1450, result_summary: "recommendation=auto_approve coverage=ok", created_at: "2026-04-12T08:38:00Z" },
  { id: "log-003", agent_id: "felix", trigger: "receipt_uploaded",    status: "completed", tokens_used: 1124, duration_ms: 2100, result_summary: "audit=clean auto_approved=True",     created_at: "2026-04-12T08:35:00Z" },
  { id: "log-004", agent_id: "hera",  trigger: "chat_message",        status: "completed", tokens_used: 441,  duration_ms: 980,  result_summary: "escalated=False sources=2",          created_at: "2026-04-12T08:32:00Z" },
  { id: "log-005", agent_id: "nova",  trigger: "employee_created",    status: "completed", tokens_used: 812,  duration_ms: 1870, result_summary: "trigger=employee_created escalated=False", created_at: "2026-04-12T08:20:00Z" },
  { id: "log-006", agent_id: "plex",  trigger: "weekly_planning_cron",status: "completed", tokens_used: 2041, duration_ms: 4100, result_summary: "alert=warning gaps=2 drafts=3",      created_at: "2026-04-12T07:00:00Z" },
  { id: "log-007", agent_id: "aria",  trigger: "cv_uploaded",         status: "failed",    tokens_used: 200,  duration_ms: 8000, result_summary: "",                                   created_at: "2026-04-11T16:45:00Z" },
  { id: "log-008", agent_id: "lena",  trigger: "leave_request_submitted", status: "completed", tokens_used: 880, duration_ms: 1320, result_summary: "recommendation=escalate coverage=tight", created_at: "2026-04-11T15:30:00Z" },
];

const MOCK_AGENT_STATS: Record<string, { runs_today: number; success_rate: number; avg_ms: number; avg_tokens: number }> = {
  aria:  { runs_today: 4,  success_rate: 75,  avg_ms: 3200, avg_tokens: 1750 },
  lena:  { runs_today: 8,  success_rate: 100, avg_ms: 1400, avg_tokens: 900  },
  petra: { runs_today: 0,  success_rate: 100, avg_ms: 0,    avg_tokens: 0    },
  nova:  { runs_today: 2,  success_rate: 100, avg_ms: 1900, avg_tokens: 820  },
  plex:  { runs_today: 1,  success_rate: 100, avg_ms: 4100, avg_tokens: 2040 },
  felix: { runs_today: 7,  success_rate: 100, avg_ms: 2100, avg_tokens: 1100 },
  hera:  { runs_today: 23, success_rate: 100, avg_ms: 980,  avg_tokens: 450  },
};

function AgentCard({ agentId }: { agentId: string }) {
  const meta = AGENT_META[agentId];
  const stats = MOCK_AGENT_STATS[agentId];
  const isActive = stats.runs_today > 0;

  return (
    <div className="hrm-card">
      {/* Header */}
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 14 }}>
        <div style={{
          width: 40, height: 40, borderRadius: 10,
          background: meta.color, display: "flex",
          alignItems: "center", justifyContent: "center",
          fontSize: 11, fontWeight: 700,
          color: ["#1AE8A0", "#E8C81A", "#1AE8E8"].includes(meta.color) ? "#0D3D2C" : "#fff",
        }}>
          {agentId.slice(0, 2).toUpperCase()}
        </div>
        <div style={{ flex: 1 }}>
          <p style={{ fontSize: 14, fontFamily: "Syne, sans-serif", fontWeight: 700 }}>
            {agentId.toUpperCase()}
          </p>
          <p style={{ fontSize: 10, color: "var(--text-secondary)" }}>{meta.domain}</p>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
          <div style={{
            width: 7, height: 7, borderRadius: "50%",
            background: isActive ? "#1AE8A0" : "rgba(255,255,255,0.2)",
          }} />
          <span style={{ fontSize: 10, color: "var(--text-secondary)" }}>
            {isActive ? "actief" : "idle"}
          </span>
        </div>
      </div>

      {/* Trigger */}
      <p style={{ fontSize: 10, color: "var(--text-tertiary)", marginBottom: 12 }}>
        Trigger: {meta.trigger}
      </p>

      {/* Stats */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
        <div style={{ background: "rgba(255,255,255,0.05)", borderRadius: 8, padding: 8 }}>
          <p style={{ fontSize: 18, fontFamily: "Syne, sans-serif", fontWeight: 700 }}>{stats.runs_today}</p>
          <p style={{ fontSize: 9, color: "var(--text-secondary)", textTransform: "uppercase", letterSpacing: 1 }}>Runs vandaag</p>
        </div>
        <div style={{ background: "rgba(255,255,255,0.05)", borderRadius: 8, padding: 8 }}>
          <p style={{ fontSize: 18, fontFamily: "Syne, sans-serif", fontWeight: 700, color: stats.success_rate === 100 ? "#1AE8A0" : "#E8C81A" }}>
            {stats.success_rate}%
          </p>
          <p style={{ fontSize: 9, color: "var(--text-secondary)", textTransform: "uppercase", letterSpacing: 1 }}>Slagingskans</p>
        </div>
        <div style={{ background: "rgba(255,255,255,0.05)", borderRadius: 8, padding: 8 }}>
          <p style={{ fontSize: 18, fontFamily: "Syne, sans-serif", fontWeight: 700 }}>
            {stats.avg_ms > 0 ? `${(stats.avg_ms / 1000).toFixed(1)}s` : "—"}
          </p>
          <p style={{ fontSize: 9, color: "var(--text-secondary)", textTransform: "uppercase", letterSpacing: 1 }}>Gem. duur</p>
        </div>
        <div style={{ background: "rgba(255,255,255,0.05)", borderRadius: 8, padding: 8 }}>
          <p style={{ fontSize: 18, fontFamily: "Syne, sans-serif", fontWeight: 700 }}>
            {stats.avg_tokens > 0 ? stats.avg_tokens.toLocaleString() : "—"}
          </p>
          <p style={{ fontSize: 9, color: "var(--text-secondary)", textTransform: "uppercase", letterSpacing: 1 }}>Gem. tokens</p>
        </div>
      </div>
    </div>
  );
}

export default function AgentsPage() {
  const totalRuns = Object.values(MOCK_AGENT_STATS).reduce((s, a) => s + a.runs_today, 0);
  const totalTokens = MOCK_LOGS.reduce((s, l) => s + l.tokens_used, 0);

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 24 }}>
        <div>
          <h1 style={{ fontSize: 22, fontFamily: "Syne, sans-serif", marginBottom: 4 }}>AI Agents · status</h1>
          <p style={{ fontSize: 13, color: "var(--text-secondary)" }}>
            7 agents actief · {totalRuns} runs vandaag · {totalTokens.toLocaleString()} tokens gebruikt
          </p>
        </div>
      </div>

      {/* Summary row */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 12, marginBottom: 24 }}>
        {[
          { label: "Succesvolle runs", value: MOCK_LOGS.filter(l => l.status === "completed").length, icon: <CheckCircle size={14} />, color: "#1AE8A0" },
          { label: "Mislukt",          value: MOCK_LOGS.filter(l => l.status === "failed").length,    icon: <AlertTriangle size={14} />, color: "#FF6B6B" },
          { label: "Gem. latentie",    value: `${(MOCK_LOGS.reduce((s, l) => s + l.duration_ms, 0) / MOCK_LOGS.length / 1000).toFixed(1)}s`, icon: <Clock size={14} />, color: "#6BB8FF" },
          { label: "Tokens vandaag",   value: totalTokens.toLocaleString(), icon: <Zap size={14} />, color: "#E8C81A" },
        ].map(s => (
          <div key={s.label} className="hrm-card" style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div style={{
              width: 36, height: 36, borderRadius: 8,
              background: `${s.color}22`, color: s.color,
              display: "flex", alignItems: "center", justifyContent: "center",
            }}>{s.icon}</div>
            <div>
              <p style={{ fontSize: 20, fontFamily: "Syne, sans-serif", fontWeight: 700 }}>{s.value}</p>
              <p style={{ fontSize: 10, color: "var(--text-secondary)" }}>{s.label}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Agent cards grid */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 12, marginBottom: 28 }}>
        {Object.keys(AGENT_META).map(id => <AgentCard key={id} agentId={id} />)}
      </div>

      {/* Recent run log */}
      <h3 style={{ fontSize: 15, fontFamily: "Syne, sans-serif", marginBottom: 12 }}>Run log · vandaag</h3>
      <div className="hrm-card" style={{ padding: 0, overflow: "hidden" }}>
        <div style={{
          display: "grid", gridTemplateColumns: "80px 80px 1fr 80px 80px 120px",
          padding: "10px 20px", borderBottom: "1px solid var(--border)",
          fontSize: 10, textTransform: "uppercase", letterSpacing: 1, color: "var(--text-tertiary)",
        }}>
          <div>Agent</div>
          <div>Status</div>
          <div>Samenvatting</div>
          <div>Duur</div>
          <div>Tokens</div>
          <div>Tijdstip</div>
        </div>

        {MOCK_LOGS.map((log, i) => {
          const meta = AGENT_META[log.agent_id];
          const time = new Date(log.created_at).toLocaleTimeString("nl-NL", { hour: "2-digit", minute: "2-digit" });

          return (
            <div key={log.id} style={{
              display: "grid", gridTemplateColumns: "80px 80px 1fr 80px 80px 120px",
              alignItems: "center", padding: "11px 20px",
              borderBottom: i < MOCK_LOGS.length - 1 ? "1px solid var(--border)" : "none",
            }}>
              <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                <div style={{
                  width: 22, height: 22, borderRadius: 5,
                  background: meta.color, display: "flex",
                  alignItems: "center", justifyContent: "center",
                  fontSize: 8, fontWeight: 700,
                  color: ["#1AE8A0", "#E8C81A", "#1AE8E8"].includes(meta.color) ? "#0D3D2C" : "#fff",
                }}>
                  {log.agent_id.slice(0, 2).toUpperCase()}
                </div>
                <span style={{ fontSize: 12, fontWeight: 500 }}>{log.agent_id.toUpperCase()}</span>
              </div>

              <div>
                <span className={`badge ${log.status === "completed" ? "badge-approved" : "badge-rejected"}`}>
                  {log.status === "completed" ? "✓" : "✗"} {log.status}
                </span>
              </div>

              <div style={{ fontSize: 11, color: "var(--text-secondary)" }}>
                {log.result_summary || "—"}
              </div>

              <div style={{ fontSize: 11, fontFamily: "Syne, sans-serif" }}>
                {(log.duration_ms / 1000).toFixed(1)}s
              </div>

              <div style={{ fontSize: 11 }}>{log.tokens_used.toLocaleString()}</div>

              <div style={{ fontSize: 11, color: "var(--text-secondary)" }}>{time}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
