/**
 * Tests for the API client helpers in lib/api.ts.
 * Verifies that each domain helper hits the correct endpoint and passes data through.
 */
import { vi, describe, it, expect, beforeEach } from "vitest";
import axios from "axios";

// Mock axios so no real HTTP calls are made
vi.mock("axios", () => {
  const mockInstance = {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
    interceptors: {
      request: { use: vi.fn() },
      response: { use: vi.fn() },
    },
  };
  return {
    default: {
      create: vi.fn(() => mockInstance),
    },
  };
});

// Mock Supabase so getAccessToken resolves immediately
vi.mock("@/lib/supabase", () => ({
  createBrowserClient: () => ({
    auth: {
      getSession: vi.fn().mockResolvedValue({ data: { session: { access_token: "test-token" } } }),
    },
  }),
}));

// Re-import after mocks are in place
import {
  expenseApi,
  leaveApi,
  planningApi,
  employeeApi,
  recruitmentApi,
  performanceApi,
  payrollApi,
} from "@/lib/api";

// Get a reference to the mock axios instance
const mockAxios = (axios as unknown as { create: ReturnType<typeof vi.fn> }).create();

function mockGet(data: unknown) {
  (mockAxios.get as ReturnType<typeof vi.fn>).mockResolvedValueOnce({ data });
}
function mockPost(data: unknown) {
  (mockAxios.post as ReturnType<typeof vi.fn>).mockResolvedValueOnce({ data });
}
function mockPatch(data: unknown) {
  (mockAxios.patch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({ data });
}

describe("expenseApi", () => {
  beforeEach(() => vi.clearAllMocks());

  it("listClaims calls GET /expenses/claims/", async () => {
    mockGet({ results: [] });
    const result = await expenseApi.listClaims();
    expect(mockAxios.get).toHaveBeenCalledWith("/expenses/claims/", expect.any(Object));
    expect(result).toEqual({ results: [] });
  });

  it("approveClaim calls POST with note", async () => {
    mockPost({ status: "approved" });
    await expenseApi.approveClaim("cl-001", "looks good");
    expect(mockAxios.post).toHaveBeenCalledWith(
      "/expenses/claims/cl-001/approve/",
      { note: "looks good" }
    );
  });

  it("rejectClaim calls POST with reason", async () => {
    mockPost({ status: "rejected" });
    await expenseApi.rejectClaim("cl-001", "over limit");
    expect(mockAxios.post).toHaveBeenCalledWith(
      "/expenses/claims/cl-001/reject/",
      { reason: "over limit" }
    );
  });
});

describe("leaveApi", () => {
  beforeEach(() => vi.clearAllMocks());

  it("createRequest calls POST /leave/requests/", async () => {
    mockPost({ id: "lr-001" });
    await leaveApi.createRequest({ leave_type: "annual", start_date: "2026-05-01", end_date: "2026-05-02" });
    expect(mockAxios.post).toHaveBeenCalledWith(
      "/leave/requests/",
      expect.objectContaining({ leave_type: "annual" })
    );
  });

  it("approveRequest calls POST /leave/requests/{id}/approve/", async () => {
    mockPost({ status: "approved" });
    await leaveApi.approveRequest("lr-001");
    expect(mockAxios.post).toHaveBeenCalledWith("/leave/requests/lr-001/approve/");
  });

  it("balances passes year param", async () => {
    mockGet({ annual: 15 });
    await leaveApi.balances(2026);
    expect(mockAxios.get).toHaveBeenCalledWith(
      "/leave/balances/",
      expect.objectContaining({ params: { year: 2026 } })
    );
  });
});

describe("recruitmentApi", () => {
  beforeEach(() => vi.clearAllMocks());

  it("listApplications calls GET with params", async () => {
    mockGet({ results: [] });
    await recruitmentApi.listApplications({ job_id: "job-001" });
    expect(mockAxios.get).toHaveBeenCalledWith(
      "/recruitment/applications/",
      expect.objectContaining({ params: { job_id: "job-001" } })
    );
  });

  it("advanceStage calls POST with stage and note", async () => {
    mockPost({ stage: "interview" });
    await recruitmentApi.advanceStage("app-001", "interview", "Strong profile");
    expect(mockAxios.post).toHaveBeenCalledWith(
      "/recruitment/applications/app-001/advance/",
      { stage: "interview", note: "Strong profile" }
    );
  });
});

describe("performanceApi", () => {
  beforeEach(() => vi.clearAllMocks());

  it("updateReview calls PATCH", async () => {
    mockPatch({ id: "rev-001" });
    await performanceApi.updateReview("rev-001", { rating: 4 });
    expect(mockAxios.patch).toHaveBeenCalledWith(
      "/performance/reviews/rev-001/",
      { rating: 4 }
    );
  });

  it("shareWithEmployee calls POST /share/", async () => {
    mockPost({ shared: true });
    await performanceApi.shareWithEmployee("rev-001");
    expect(mockAxios.post).toHaveBeenCalledWith("/performance/reviews/rev-001/share/");
  });
});

describe("payrollApi", () => {
  beforeEach(() => vi.clearAllMocks());

  it("runPayroll posts period", async () => {
    mockPost({ status: "started" });
    await payrollApi.runPayroll("2026-04");
    expect(mockAxios.post).toHaveBeenCalledWith(
      "/payroll/records/run/",
      { period: "2026-04" }
    );
  });
});

describe("employeeApi", () => {
  beforeEach(() => vi.clearAllMocks());

  it("list calls GET /employees/", async () => {
    mockGet({ results: [] });
    await employeeApi.list();
    expect(mockAxios.get).toHaveBeenCalledWith("/employees/", expect.any(Object));
  });

  it("updateProfile calls PATCH with data", async () => {
    mockPatch({ id: "emp-001" });
    await employeeApi.updateProfile("emp-001", { phone: "+31 6 99999999" });
    expect(mockAxios.patch).toHaveBeenCalledWith(
      "/employees/emp-001/",
      { phone: "+31 6 99999999" }
    );
  });
});

describe("planningApi", () => {
  beforeEach(() => vi.clearAllMocks());

  it("getTeamGrid passes start/end/department params", async () => {
    mockGet({ days: [] });
    await planningApi.getTeamGrid("2026-05-04", "2026-05-08", "dept-eng");
    expect(mockAxios.get).toHaveBeenCalledWith(
      "/planning/slots/team-grid/",
      expect.objectContaining({
        params: { start: "2026-05-04", end: "2026-05-08", department: "dept-eng" },
      })
    );
  });
});
