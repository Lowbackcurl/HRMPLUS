"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Home, CalendarDays, Receipt, MessageSquare,
  User, Bell, LogOut, ChevronDown,
} from "lucide-react";

const NAV = [
  { href: "/me",          label: "Overzicht",      icon: Home },
  { href: "/me/leave",    label: "Mijn verlof",    icon: CalendarDays },
  { href: "/me/expenses", label: "Declaraties",    icon: Receipt },
  { href: "/me/hera",     label: "HR Assistent",   icon: MessageSquare },
  { href: "/me/profile",  label: "Mijn profiel",   icon: User },
];

export default function EmployeeLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <div style={{ minHeight: "100vh", background: "var(--plum)" }}>
      {/* Top nav bar */}
      <header style={{
        height: 60, display: "flex", alignItems: "center",
        padding: "0 32px", borderBottom: "1px solid var(--border)",
        background: "var(--bg-sidebar)", position: "sticky", top: 0, zIndex: 50,
      }}>
        {/* Logo */}
        <div style={{ marginRight: 32 }}>
          <span style={{ fontFamily: "Syne, sans-serif", fontWeight: 800, fontSize: 20 }}>
            HRM<span style={{ color: "var(--orange)" }}>+</span>
          </span>
        </div>

        {/* Nav */}
        <nav style={{ display: "flex", gap: 2, flex: 1 }}>
          {NAV.map(item => {
            const active = pathname === item.href || (item.href !== "/me" && pathname.startsWith(item.href));
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                style={{
                  display: "flex", alignItems: "center", gap: 7,
                  padding: "7px 14px", borderRadius: 8, fontSize: 13, fontWeight: 500,
                  textDecoration: "none", transition: "all 0.15s",
                  background: active ? "rgba(232,97,26,0.15)" : "transparent",
                  color: active ? "var(--orange)" : "var(--text-secondary)",
                  border: active ? "1px solid rgba(232,97,26,0.3)" : "1px solid transparent",
                }}
              >
                <Icon size={14} />
                {item.label}
              </Link>
            );
          })}
        </nav>

        {/* Right: notifications + user */}
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <button style={{
            width: 34, height: 34, borderRadius: "50%",
            background: "rgba(255,255,255,0.07)", border: "1px solid var(--border)",
            display: "flex", alignItems: "center", justifyContent: "center",
            cursor: "pointer", position: "relative",
          }}>
            <Bell size={14} />
            <span style={{
              position: "absolute", top: 8, right: 8,
              width: 6, height: 6, borderRadius: "50%",
              background: "var(--orange)", border: "1px solid var(--plum-dark)",
            }} />
          </button>

          <div style={{ display: "flex", alignItems: "center", gap: 8, cursor: "pointer" }}>
            <div style={{
              width: 32, height: 32, borderRadius: "50%", background: "var(--orange)",
              display: "flex", alignItems: "center", justifyContent: "center",
              fontSize: 11, fontWeight: 700,
            }}>MV</div>
            <div>
              <p style={{ fontSize: 12, fontWeight: 500, lineHeight: 1.2 }}>Marieke van Dijk</p>
              <p style={{ fontSize: 10, color: "var(--text-secondary)" }}>Senior Engineer</p>
            </div>
            <ChevronDown size={12} color="var(--text-secondary)" />
          </div>
        </div>
      </header>

      {/* Page content */}
      <main style={{ maxWidth: 1100, margin: "0 auto", padding: "28px 32px" }}>
        {children}
      </main>
    </div>
  );
}
