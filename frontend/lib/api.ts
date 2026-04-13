/**
 * Django backend API client for HRM+.
 * Automatically attaches the Supabase JWT to all requests.
 * Use this in Next.js API routes and Server Components.
 *
 * Usage:
 *   import { apiClient } from "@/lib/api"
 *   const claims = await apiClient.get("/expenses/claims/")
 */

import axios, { type AxiosInstance, type AxiosRequestConfig } from "axios";
import { createBrowserClient } from "./supabase";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** Get the current Supabase session JWT (browser only) */
async function getAccessToken(): Promise<string | null> {
  const supabase = createBrowserClient();
  const { data } = await supabase.auth.getSession();
  return data.session?.access_token ?? null;
}

function makeClient(): AxiosInstance {
  const client = axios.create({
    baseURL: `${BASE_URL}/api/v1`,
    headers: { "Content-Type": "application/json" },
    timeout: 30_000,
  });

  // Attach JWT on every request
  client.interceptors.request.use(async (config) => {
    const token = await getAccessToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  });

  // Global error handling
  client.interceptors.response.use(
    (res) => res,
    (err) => {
      // Don't auto-redirect on 401 — queries handle their own error states
      // and the middleware handles session expiry on navigation.
      return Promise.reject(err);
    }
  );

  return client;
}

export const apiClient = makeClient();

// ─── Typed API helpers ────────────────────────────────────────────────────────

export const expenseApi = {
  listClaims: (params?: Record<string, string>) =>
    apiClient.get("/expenses/claims/", { params }).then((r) => r.data),
  getClaim: (id: string) =>
    apiClient.get(`/expenses/claims/${id}/`).then((r) => r.data),
  createClaim: (data: unknown) =>
    apiClient.post("/expenses/claims/", data).then((r) => r.data),
  submitClaim: (id: string) =>
    apiClient.post(`/expenses/claims/${id}/submit/`).then((r) => r.data),
  approveClaim: (id: string, note?: string) =>
    apiClient.post(`/expenses/claims/${id}/approve/`, { note }).then((r) => r.data),
  rejectClaim: (id: string, reason: string) =>
    apiClient.post(`/expenses/claims/${id}/reject/`, { reason }).then((r) => r.data),
  uploadReceipt: (id: string, file: File) => {
    const form = new FormData();
    form.append("receipt", file);
    return apiClient.post(`/expenses/claims/${id}/upload-receipt/`, form, {
      headers: { "Content-Type": "multipart/form-data" },
    }).then((r) => r.data);
  },
  pendingApproval: () =>
    apiClient.get("/expenses/claims/pending-approval/").then((r) => r.data),
};

export const leaveApi = {
  listRequests: (params?: Record<string, string>) =>
    apiClient.get("/leave/requests/", { params }).then((r) => r.data),
  createRequest: (data: unknown) =>
    apiClient.post("/leave/requests/", data).then((r) => r.data),
  approveRequest: (id: string) =>
    apiClient.post(`/leave/requests/${id}/approve/`).then((r) => r.data),
  rejectRequest: (id: string, reason: string) =>
    apiClient.post(`/leave/requests/${id}/reject/`, { reason }).then((r) => r.data),
  teamCalendar: (start: string, end: string) =>
    apiClient.get("/leave/requests/team-calendar/", { params: { start, end } }).then((r) => r.data),
  balances: (year?: number) =>
    apiClient.get("/leave/balances/", { params: { year } }).then((r) => r.data),
};

export const planningApi = {
  getTeamGrid: (start: string, end: string, departmentId?: string) =>
    apiClient.get("/planning/slots/team-grid/", {
      params: { start, end, department: departmentId },
    }).then((r) => r.data),
  updateSlot: (data: unknown) =>
    apiClient.post("/planning/slots/", data).then((r) => r.data),
};

export const employeeApi = {
  list: (params?: Record<string, string>) =>
    apiClient.get("/employees/", { params }).then((r) => r.data),
  get: (id: string) =>
    apiClient.get(`/employees/${id}/`).then((r) => r.data),
  me: () =>
    apiClient.get("/employees/me/").then((r) => r.data),
  updateProfile: (id: string, data: unknown) =>
    apiClient.patch(`/employees/${id}/`, data).then((r) => r.data),
};

export const recruitmentApi = {
  listJobs: (params?: Record<string, string>) =>
    apiClient.get("/recruitment/jobs/", { params }).then((r) => r.data),
  getJob: (id: string) =>
    apiClient.get(`/recruitment/jobs/${id}/`).then((r) => r.data),
  createJob: (data: unknown) =>
    apiClient.post("/recruitment/jobs/", data).then((r) => r.data),
  listApplications: (params?: Record<string, string>) =>
    apiClient.get("/recruitment/applications/", { params }).then((r) => r.data),
  getApplication: (id: string) =>
    apiClient.get(`/recruitment/applications/${id}/`).then((r) => r.data),
  advanceStage: (id: string, stage: string, note?: string) =>
    apiClient.post(`/recruitment/applications/${id}/advance/`, { stage, note }).then((r) => r.data),
  rejectApplication: (id: string, reason: string) =>
    apiClient.post(`/recruitment/applications/${id}/reject/`, { reason }).then((r) => r.data),
  uploadCv: (applicationId: string, file: File) => {
    const form = new FormData();
    form.append("cv", file);
    return apiClient.post(`/recruitment/applications/${applicationId}/upload-cv/`, form, {
      headers: { "Content-Type": "multipart/form-data" },
    }).then((r) => r.data);
  },
  ariaScore: (applicationId: string) =>
    apiClient.get(`/recruitment/applications/${applicationId}/aria-score/`).then((r) => r.data),
};

export const performanceApi = {
  listCycles: (params?: Record<string, string>) =>
    apiClient.get("/performance/cycles/", { params }).then((r) => r.data),
  getCycle: (id: string) =>
    apiClient.get(`/performance/cycles/${id}/`).then((r) => r.data),
  listReviews: (params?: Record<string, string>) =>
    apiClient.get("/performance/reviews/", { params }).then((r) => r.data),
  getReview: (id: string) =>
    apiClient.get(`/performance/reviews/${id}/`).then((r) => r.data),
  updateReview: (id: string, data: unknown) =>
    apiClient.patch(`/performance/reviews/${id}/`, data).then((r) => r.data),
  submitReview: (id: string) =>
    apiClient.post(`/performance/reviews/${id}/submit/`).then((r) => r.data),
  shareWithEmployee: (id: string) =>
    apiClient.post(`/performance/reviews/${id}/share/`).then((r) => r.data),
  listOkrs: (params?: Record<string, string>) =>
    apiClient.get("/performance/okrs/", { params }).then((r) => r.data),
  updateOkr: (id: string, data: unknown) =>
    apiClient.patch(`/performance/okrs/${id}/`, data).then((r) => r.data),
};

export const payrollApi = {
  listRecords: (params?: Record<string, string>) =>
    apiClient.get("/payroll/records/", { params }).then((r) => r.data),
  getRecord: (id: string) =>
    apiClient.get(`/payroll/records/${id}/`).then((r) => r.data),
  downloadPayslip: (id: string) =>
    apiClient.get(`/payroll/records/${id}/payslip/`, { responseType: "blob" }).then((r) => r.data),
  runPayroll: (period: string) =>
    apiClient.post("/payroll/records/run/", { period }).then((r) => r.data),
  exportPayroll: (period: string) =>
    apiClient.get("/payroll/records/export/", { params: { period }, responseType: "blob" }).then((r) => r.data),
};

export const notificationsApi = {
  list: () =>
    apiClient.get("/notifications/").then((r) => r.data),
  markRead: (id: string) =>
    apiClient.post(`/notifications/${id}/read/`).then((r) => r.data),
  markAllRead: () =>
    apiClient.post("/notifications/read-all/").then((r) => r.data),
};
