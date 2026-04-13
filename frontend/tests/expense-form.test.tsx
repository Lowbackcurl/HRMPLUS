/**
 * Tests for the employee expense claim form.
 * Covers: validation, FELIX auto-approve hint, receipt upload hint, API call.
 */
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { vi, describe, it, expect, beforeEach } from "vitest";

vi.mock("@/lib/api", () => ({
  expenseApi: {
    createClaim: vi.fn(),
  },
}));

import MyExpensesPage from "@/app/(employee)/me/expenses/page";
import { expenseApi } from "@/lib/api";

function renderWithQuery(ui: React.ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>);
}

describe("MyExpensesPage — expense claim form", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders category cards", () => {
    renderWithQuery(<MyExpensesPage />);
    expect(screen.getByText("Reiskosten")).toBeInTheDocument();
    expect(screen.getByText("Maaltijden")).toBeInTheDocument();
    expect(screen.getByText("Apparatuur")).toBeInTheDocument();
  });

  it("shows form on button click", async () => {
    const user = userEvent.setup();
    renderWithQuery(<MyExpensesPage />);
    await user.click(screen.getByRole("button", { name: /Declaratie indienen/i }));
    expect(screen.getByText("Nieuwe declaratie")).toBeInTheDocument();
  });

  it("shows validation errors on empty submit", async () => {
    const user = userEvent.setup();
    renderWithQuery(<MyExpensesPage />);
    await user.click(screen.getByRole("button", { name: /Declaratie indienen/i }));
    await user.click(screen.getByRole("button", { name: /Declaratie indienen →/i }));

    await waitFor(() => {
      expect(screen.getByText("Kies een categorie")).toBeInTheDocument();
    });
  });

  it("shows FELIX auto-approve hint when amount ≤ 75", async () => {
    const user = userEvent.setup();
    renderWithQuery(<MyExpensesPage />);
    await user.click(screen.getByRole("button", { name: /Declaratie indienen/i }));

    await user.selectOptions(screen.getByRole("combobox"), "cat-travel");
    const amountInput = screen.getByPlaceholderText("0.00");
    await user.clear(amountInput);
    await user.type(amountInput, "50");

    await waitFor(() => {
      expect(screen.getByText(/FELIX keurt dit waarschijnlijk automatisch goed/i)).toBeInTheDocument();
    });
  });

  it("does NOT show auto-approve hint when amount > 75", async () => {
    const user = userEvent.setup();
    renderWithQuery(<MyExpensesPage />);
    await user.click(screen.getByRole("button", { name: /Declaratie indienen/i }));

    await user.selectOptions(screen.getByRole("combobox"), "cat-travel");
    const amountInput = screen.getByPlaceholderText("0.00");
    await user.clear(amountInput);
    await user.type(amountInput, "150");

    // Hint should NOT appear
    expect(screen.queryByText(/FELIX keurt dit waarschijnlijk automatisch goed/i)).not.toBeInTheDocument();
  });

  it("calls expenseApi.createClaim on valid submission", async () => {
    const user = userEvent.setup();
    (expenseApi.createClaim as ReturnType<typeof vi.fn>).mockResolvedValueOnce({ id: "cl-new" });

    const { container } = renderWithQuery(<MyExpensesPage />);
    await user.click(screen.getByRole("button", { name: /Declaratie indienen/i }));

    await user.selectOptions(screen.getByRole("combobox"), "cat-travel");
    await user.type(screen.getByPlaceholderText("0.00"), "45");
    await user.type(screen.getByPlaceholderText(/Korte omschrijving/i), "Treinreis Rotterdam");
    const dateInput = container.querySelector<HTMLInputElement>('input[type="date"]')!;
    await user.type(dateInput, "2026-04-10");

    await user.click(screen.getByRole("button", { name: /Declaratie indienen →/i }));

    await waitFor(() => {
      expect(expenseApi.createClaim).toHaveBeenCalledWith(
        expect.objectContaining({
          category_id: "cat-travel",
          amount: 45,
          description: "Treinreis Rotterdam",
        })
      );
    });
  });

  it("shows success state after submission", async () => {
    const user = userEvent.setup();
    (expenseApi.createClaim as ReturnType<typeof vi.fn>).mockResolvedValueOnce({ id: "cl-new" });

    const { container } = renderWithQuery(<MyExpensesPage />);
    await user.click(screen.getByRole("button", { name: /Declaratie indienen/i }));

    await user.selectOptions(screen.getByRole("combobox"), "cat-travel");
    await user.type(screen.getByPlaceholderText("0.00"), "45");
    await user.type(screen.getByPlaceholderText(/Korte omschrijving/i), "Treinreis Rotterdam");
    const dateInput = container.querySelector<HTMLInputElement>('input[type="date"]')!;
    await user.type(dateInput, "2026-04-10");

    await user.click(screen.getByRole("button", { name: /Declaratie indienen →/i }));

    await waitFor(() => {
      expect(screen.getByText("Declaratie ingediend!")).toBeInTheDocument();
    });
  });

  it("cancels form and hides it", async () => {
    const user = userEvent.setup();
    renderWithQuery(<MyExpensesPage />);
    await user.click(screen.getByRole("button", { name: /Declaratie indienen/i }));
    expect(screen.getByText("Nieuwe declaratie")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Annuleren/i }));
    expect(screen.queryByText("Nieuwe declaratie")).not.toBeInTheDocument();
  });

  it("renders existing claims list", () => {
    renderWithQuery(<MyExpensesPage />);
    expect(screen.getByText("Treinreis Amsterdam-Utrecht")).toBeInTheDocument();
    expect(screen.getByText("Teamlunch klant")).toBeInTheDocument();
  });
});
