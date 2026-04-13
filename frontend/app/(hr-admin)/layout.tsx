"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard, Users, CalendarDays, TrendingUp,
  Briefcase, CreditCard, Calendar, Receipt,
  Bot, MessageSquare, ChevronRight, Bell, Plus,
} from "lucide-react";

const navSections = [
  {
    label: "Main",
    items: [
      { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
      { href: "/employees", label: "Medewerkers", icon: Users },
      { href: "/recruitment", label: "Recruitment", icon: Briefcase, badge: 4 },
    ],
  },
  {
    label: "Workforce",
    items: [
      { href: "/planning", label: "Planning", icon: Calendar },
      { href: "/leave", label: "Verlof & verzuim", icon: CalendarDays, badge: 3 },
      { href: "/performance", label: "Performance", icon: TrendingUp },
    ],
  },
  {
    label: "Finance",
    items: [
      { href: "/expenses", label: "Declaraties", icon: Receipt, badge: 7 },
      { href: "/payroll", label: "Payroll", icon: CreditCard },
    ],
  },
  {
    label: "AI",
    items: [
      { href: "/agents", label: "Agents", icon: Bot },
      { href: "/hera", label: "HERA chat", icon: MessageSquare },
    ],
  },
];

export default function HRAdminLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div style={{ display: "flex", minHeight: "100vh", background: "var(--plum)" }}>
      {/* Sidebar */}
      <aside style={{
        width: collapsed ? 64 : 220,
        flexShrink: 0,
        background: "var(--bg-sidebar)",
        display: "flex",
        flexDirection: "column",
        transition: "width 0.2s",
        overflow: "hidden",
      }}>
        {/* Logo */}
        <div style={{ padding: "28px 24px 24px", borderBottom: "1px solid var(--border)" }}>
          {!collapsed ? (
            <div>
              <span style={{ fontFamily: "Syne, sans-serif", fontWeight: 800, fontSize: 22 }}>
                HRM<span style={{ color: "var(--orange)" }}>+</span>
              </span>
              <p style={{ fontSize: 10, color: "var(--text-secondary)", letterSpacing: "1px",
                textTransform: "uppercase", marginTop: 2 }}>people platform</p>
            </div>
          ) : (
            <span style={{ fontFamily: "Syne, sans-serif", fontWeight: 800, fontSize: 20 }}>
              H<span style={{ color: "var(--orange)" }}>+</span>
            </span>
          )}
        </div>

        {/* Nav */}
        <nav style={{ flex: 1, padding: "8px 0", overflowY: "auto" }}>
          {navSections.map((section) => (
            <div key={section.label} style={{ marginBottom: 8 }}>
              {!collapsed && (
                <p style={{ padding: "12px 24px 4px", fontSize: 9, fontWeight: 500,
                  letterSpacing: "1.5px", textTransform: "uppercase",
                  color: "var(--text-tertiary)" }}>
                  {section.label}
                </p>
              )}
              {section.items.map((item) => {
                const active = pathname.startsWith(item.href);
                const Icon = item.icon;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className="nav-item"
                    style={active ? {
                      background: "var(--orange)", color: "#fff",
                      margin: "2px 8px", borderRadius: 8,
                    } : { margin: "2px 8px" }}
                  >
                    <Icon size={16} />
                    {!collapsed && (
                      <>
                        <span style={{ flex: 1 }}>{item.label}</span>
                        {item.badge && (
                          <span style={{
                            background: active ? "rgba(255,255,255,0.25)" : "var(--orange)",
                            color: "#fff", fontSize: 10, fontWeight: 600,
                            padding: "1px 6px", borderRadius: 20,
                          }}>
                            {item.badge}
                          </span>
                        )}
                      </>
                    )}
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>

        {/* User pill */}
        <div style={{ padding: 16, borderTop: "1px solid var(--border)" }}>
          {!collapsed ? (
            <div style={{
              display: "flex", alignItems: "center", gap: 10,
              background: "rgba(255,255,255,0.07)", borderRadius: 10, padding: "10px 12px",
              cursor: "pointer",
            }}>
              <div style={{
                width: 30, height: 30, borderRadius: "50%",
                background: "var(--orange)", display: "flex",
                alignItems: "center", justifyContent: "center",
                fontSize: 11, fontWeight: 700, flexShrink: 0,
              }}>SR</div>
              <div>
                <p style={{ fontSize: 12, fontWeight: 500 }}>Sarah R.</p>
                <p style={{ fontSize: 10, color: "var(--text-secondary)" }}>HR Manager</p>
              </div>
            </div>
          ) : (
            <div style={{
              width: 30, height: 30, borderRadius: "50%", background: "var(--orange)",
              display: "flex", alignItems: "center", justifyContent: "center",
              fontSize: 11, fontWeight: 700, cursor: "pointer",
            }}>SR</div>
          )}
        </div>
      </aside>

      {/* Main */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden" }}>
        {/* Topbar */}
        <header style={{
          padding: "0 32px", height: 64, display: "flex", alignItems: "center", gap: 16,
          borderBottom: "1px solid var(--border)", flexShrink: 0,
        }}>
          <button
            onClick={() => setCollapsed(!collapsed)}
            style={{ background: "none", border: "none", color: "var(--text-secondary)",
              cursor: "pointer", padding: 4 }}
          >
            <ChevronRight size={18} style={{
              transform: collapsed ? "rotate(0deg)" : "rotate(180deg)",
              transition: "transform 0.2s",
            }} />
          </button>

          <div style={{ flex: 1 }} />

          <input
            className="hrm-input"
            placeholder="Zoek medewerkers, documenten…"
            style={{ width: 220, padding: "8px 14px", fontSize: 13 }}
          />

          <button style={{
            width: 36, height: 36, borderRadius: "50%",
            background: "rgba(255,255,255,0.08)", border: "1px solid var(--border)",
            display: "flex", alignItems: "center", justifyContent: "center",
            cursor: "pointer", position: "relative",
          }}>
            <Bell size={16} />
            <span style={{
              position: "absolute", top: 8, right: 8,
              width: 7, height: 7, borderRadius: "50%",
              background: "var(--orange)", border: "1px solid var(--plum)",
            }} />
          </button>

          <button className="btn-primary" style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <Plus size={14} />
            Medewerker toevoegen
          </button>
        </header>

        {/* Page content */}
        <main style={{ flex: 1, overflow: "auto", padding: "28px 32px" }}>
          {children}
        </main>
      </div>
    </div>
  );
}
