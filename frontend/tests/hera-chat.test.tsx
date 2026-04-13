/**
 * Tests for the employee HERA chat page.
 * Covers: initial message rendering, quick question dispatch, mock response, input send.
 */
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect } from "vitest";

import EmployeeHeraPage from "@/app/(employee)/me/hera/page";

// The HERA mock delay is 700–1200ms — use a 3s waitFor timeout to cover it.
const WAIT = { timeout: 3000 };

describe("EmployeeHeraPage — HERA chat", () => {
  it("renders HERA header and initial greeting", () => {
    render(<EmployeeHeraPage />);
    expect(screen.getByText(/HERA · HR Assistent/i)).toBeInTheDocument();
    expect(screen.getByText(/Hoi! Ik ben HERA/i)).toBeInTheDocument();
  });

  it("renders quick question buttons", () => {
    render(<EmployeeHeraPage />);
    expect(screen.getByRole("button", { name: /Hoeveel vakantiedagen/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Hoe meld ik me ziek/i })).toBeInTheDocument();
  });

  it("shows privacy disclaimer", () => {
    render(<EmployeeHeraPage />);
    expect(screen.getByText(/HERA deelt nooit gegevens van collega/i)).toBeInTheDocument();
  });

  it("appends user message when quick question is clicked", async () => {
    const user = userEvent.setup();
    render(<EmployeeHeraPage />);
    await user.click(screen.getByRole("button", { name: /Hoeveel vakantiedagen/i }));
    // The question text appears both in the quick-button and as the user chat message
    const matches = screen.getAllByText("Hoeveel vakantiedagen heb ik nog?");
    expect(matches.length).toBeGreaterThanOrEqual(2);
  });

  it("receives HERA response about vakantiedagen", async () => {
    const user = userEvent.setup();
    render(<EmployeeHeraPage />);
    await user.click(screen.getByRole("button", { name: /Hoeveel vakantiedagen/i }));
    await waitFor(() => {
      expect(screen.getByText(/15 vakantiedagen/i)).toBeInTheDocument();
    }, WAIT);
  });

  it("responds to typed message with declaratie reply", async () => {
    const user = userEvent.setup();
    render(<EmployeeHeraPage />);
    const input = screen.getByPlaceholderText(/Stel een vraag/i);
    await user.type(input, "declaratie");
    await user.keyboard("{Enter}");
    await waitFor(() => {
      expect(screen.getByText(/FELIX/i)).toBeInTheDocument();
    }, WAIT);
  });

  it("returns fallback for unknown question", async () => {
    const user = userEvent.setup();
    render(<EmployeeHeraPage />);
    const input = screen.getByPlaceholderText(/Stel een vraag/i);
    await user.type(input, "onbekende vraag xyz");
    await user.keyboard("{Enter}");
    await waitFor(() => {
      expect(screen.getByText(/hr@bedrijf\.nl/i)).toBeInTheDocument();
    }, WAIT);
  });

  it("shows ziek response for sick leave question", async () => {
    const user = userEvent.setup();
    render(<EmployeeHeraPage />);
    await user.click(screen.getByRole("button", { name: /Hoe meld ik me ziek/i }));
    await waitFor(() => {
      expect(screen.getByText(/09:00/i)).toBeInTheDocument();
    }, WAIT);
  });
});
