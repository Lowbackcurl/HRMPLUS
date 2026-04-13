/**
 * Supabase Realtime hooks for HRM+.
 *
 * These hooks subscribe to Postgres changes on specific tables and
 * invalidate the relevant React Query cache entries so the UI updates
 * automatically without manual refreshes.
 *
 * Usage:
 *   useLeaveRealtime()   — in the HR leave management page
 *   usePlanningRealtime(departmentId) — in the planning grid
 *   useExpenseRealtime() — in the expense management page
 */

"use client";

import { useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { createBrowserClient } from "./supabase";

/** Invalidates leave request queries when any leave_requests row changes. */
export function useLeaveRealtime() {
  const qc = useQueryClient();

  useEffect(() => {
    const supabase = createBrowserClient();
    const channel = supabase
      .channel("hrm:leave_requests")
      .on(
        "postgres_changes",
        { event: "*", schema: "public", table: "leave_requests" },
        () => {
          qc.invalidateQueries({ queryKey: ["leave"] });
        }
      )
      .subscribe();

    return () => {
      supabase.removeChannel(channel);
    };
  }, [qc]);
}

/** Invalidates planning slot queries for a specific department when slots change. */
export function usePlanningRealtime(departmentId?: string) {
  const qc = useQueryClient();

  useEffect(() => {
    const supabase = createBrowserClient();
    const filter = departmentId
      ? `department_id=eq.${departmentId}`
      : undefined;

    const channel = supabase
      .channel(`hrm:planning_slots:${departmentId ?? "all"}`)
      .on(
        "postgres_changes",
        {
          event: "*",
          schema: "public",
          table: "planning_slots",
          ...(filter ? { filter } : {}),
        },
        () => {
          qc.invalidateQueries({ queryKey: ["planning"] });
        }
      )
      .subscribe();

    return () => {
      supabase.removeChannel(channel);
    };
  }, [qc, departmentId]);
}

/** Invalidates expense claim queries when any claim changes. */
export function useExpenseRealtime() {
  const qc = useQueryClient();

  useEffect(() => {
    const supabase = createBrowserClient();
    const channel = supabase
      .channel("hrm:expense_claims")
      .on(
        "postgres_changes",
        { event: "*", schema: "public", table: "expense_claims" },
        () => {
          qc.invalidateQueries({ queryKey: ["expenses"] });
        }
      )
      .subscribe();

    return () => {
      supabase.removeChannel(channel);
    };
  }, [qc]);
}

/** Invalidates employee data when a profile is updated (e.g. onboarding status). */
export function useEmployeeRealtime(employeeId?: string) {
  const qc = useQueryClient();

  useEffect(() => {
    if (!employeeId) return;
    const supabase = createBrowserClient();
    const channel = supabase
      .channel(`hrm:employees:${employeeId}`)
      .on(
        "postgres_changes",
        {
          event: "UPDATE",
          schema: "public",
          table: "employees",
          filter: `id=eq.${employeeId}`,
        },
        () => {
          qc.invalidateQueries({ queryKey: ["employee", employeeId] });
          qc.invalidateQueries({ queryKey: ["employees"] });
        }
      )
      .subscribe();

    return () => {
      supabase.removeChannel(channel);
    };
  }, [qc, employeeId]);
}
