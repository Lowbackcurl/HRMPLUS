/**
 * Tests for the employee leave request form.
 * Covers: field validation, days-calculation hint, API mutation call, success state.
 */
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { fireEvent } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { vi, describe, it, expect, beforeEach } from "vitest";

vi.mock("@/lib/api", () => ({
  leaveApi: {
    createRequest: vi.fn(),
  },
}));

import MyLeavePage from "@/app/(employee)/me/leave/page";
import { leaveSchema } from "@/lib/schemas/leave";
import { leaveApi } from "@/lib/api";

function renderWithQuery(ui: React.ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>);
}

async function openForm(user: ReturnType<typeof userEvent.setup>, container: HTMLElement) {
  await user.click(screen.getByRole("button", { name: /Verlof aanvragen/i }));
  const dateInputs = container.querySelectorAll<HTMLInputElement>('input[type="date"]');
  return { startInput: dateInputs[0], endInput: dateInputs[1] };
}

describe("MyLeavePage — leave request form", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders leave balance section heading", () => {
    renderWithQuery(<MyLeavePage />);
    // The balance card labels are rendered as <p> elements — use getAllByText and check at least one exists
    const elements = screen.getAllByText("Jaarlijks verlof");
    expect(elements.length).toBeGreaterThanOrEqual(1);
  });

  it("renders leave request history", () => {
    renderWithQuery(<MyLeavePage />);
    expect(screen.getByText("Mijn verlofverzoeken")).toBeInTheDocument();
  });

  it("shows form when button is clicked", async () => {
    const user = userEvent.setup();
    renderWithQuery(<MyLeavePage />);
    await user.click(screen.getByRole("button", { name: /Verlof aanvragen/i }));
    expect(screen.getByText("Nieuwe verlofaanvraag")).toBeInTheDocument();
  });

  it("shows validation error when submitting empty form", async () => {
    const user = userEvent.setup();
    renderWithQuery(<MyLeavePage />);
    await user.click(screen.getByRole("button", { name: /Verlof aanvragen/i }));
    await user.click(screen.getByRole("button", { name: /Aanvraag indienen →/i }));

    await waitFor(() => {
      expect(screen.getByText("Kies een verloftype")).toBeInTheDocument();
    });
  });

  it("shows days-requested hint when valid dates are entered", async () => {
    const user = userEvent.setup();
    const { container } = renderWithQuery(<MyLeavePage />);
    const { startInput, endInput } = await openForm(user, container);

    fireEvent.change(startInput, { target: { value: "2026-05-04" } });
    fireEvent.change(endInput, { target: { value: "2026-05-08" } });

    await waitFor(() => {
      expect(screen.getByText(/5 werkdagen/i)).toBeInTheDocument();
    });
  });

  it("calls leaveApi.createRequest on valid submission", async () => {
    const user = userEvent.setup();
    (leaveApi.createRequest as ReturnType<typeof vi.fn>).mockResolvedValueOnce({ id: "lr-new" });

    const { container } = renderWithQuery(<MyLeavePage />);
    const { startInput, endInput } = await openForm(user, container);

    await user.selectOptions(screen.getByRole("combobox"), "annual");
    fireEvent.change(startInput, { target: { value: "2026-05-04" } });
    fireEvent.change(endInput, { target: { value: "2026-05-08" } });
    await user.click(screen.getByRole("button", { name: /Aanvraag indienen →/i }));

    await waitFor(() => {
      expect(leaveApi.createRequest).toHaveBeenCalledWith(
        expect.objectContaining({
          leave_type: "annual",
          start_date: "2026-05-04",
          end_date: "2026-05-08",
        })
      );
    });
  });

  it("shows success state after successful submission", async () => {
    const user = userEvent.setup();
    (leaveApi.createRequest as ReturnType<typeof vi.fn>).mockResolvedValueOnce({ id: "lr-new" });

    const { container } = renderWithQuery(<MyLeavePage />);
    const { startInput, endInput } = await openForm(user, container);

    await user.selectOptions(screen.getByRole("combobox"), "annual");
    fireEvent.change(startInput, { target: { value: "2026-05-04" } });
    fireEvent.change(endInput, { target: { value: "2026-05-08" } });
    await user.click(screen.getByRole("button", { name: /Aanvraag indienen →/i }));

    await waitFor(() => {
      expect(screen.getByText("Aanvraag ingediend!")).toBeInTheDocument();
    });
  });

  // Cross-field date validation is tested at the Zod schema level (more reliable than jsdom date input quirks)
  it("Zod schema rejects end_date before start_date", () => {
    const result = leaveSchema.safeParse({
      leave_type: "annual",
      start_date: "2026-05-08",
      end_date: "2026-05-04",
    });
    expect(result.success).toBe(false);
    if (!result.success) {
      const endErr = result.error.issues.find(i => i.path.includes("end_date"));
      expect(endErr?.message).toBe("Einddatum moet na begindatum liggen");
    }
  });

  it("Zod schema accepts end_date equal to start_date", () => {
    const result = leaveSchema.safeParse({
      leave_type: "annual",
      start_date: "2026-05-08",
      end_date: "2026-05-08",
    });
    expect(result.success).toBe(true);
  });

  it("closes form and resets when Annuleren is clicked", async () => {
    const user = userEvent.setup();
    renderWithQuery(<MyLeavePage />);
    await user.click(screen.getByRole("button", { name: /Verlof aanvragen/i }));
    expect(screen.getByText("Nieuwe verlofaanvraag")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Annuleren/i }));
    expect(screen.queryByText("Nieuwe verlofaanvraag")).not.toBeInTheDocument();
  });
});
