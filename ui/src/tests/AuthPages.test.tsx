/** @vitest-environment jsdom */
import type { ReactNode } from "react";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { LoginPage } from "../pages/LoginPage";
import { SignupPage } from "../pages/SignupPage";
import { VerifyEmailPage } from "../pages/VerifyEmailPage";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    headers: { "Content-Type": "application/json" },
    status,
  });
}

function renderWithRouter(ui: ReactNode, initialEntries = ["/"]) {
  return render(<MemoryRouter initialEntries={initialEntries}>{ui}</MemoryRouter>);
}

describe("signup", () => {
  it("validates fields and submits an account request", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(jsonResponse({ status: "verification_required" }, 201));
    vi.stubGlobal("fetch", fetchMock);
    renderWithRouter(<SignupPage />);

    fireEvent.change(screen.getByLabelText("Organization name"), {
      target: { value: "Oyaro Labs" },
    });
    fireEvent.change(screen.getByLabelText("Work email"), {
      target: { value: "owner@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "short" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create free account" }));

    expect((await screen.findByRole("alert")).textContent).toContain("Use at least 12 characters");
    expect(fetchMock).not.toHaveBeenCalled();

    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "a long test passphrase" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create free account" }));

    expect((await screen.findByRole("status")).textContent).toContain("Check your inbox");
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/auth/signup",
        expect.objectContaining({
          method: "POST",
          body: JSON.stringify({
            tenant_name: "Oyaro Labs",
            email: "owner@example.com",
            password: "a long test passphrase", // pragma: allowlist secret
          }),
        }),
      );
    });
  });

  it("surfaces API errors such as disposable-email rejection", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          jsonResponse({ detail: "Disposable email addresses are not allowed" }, 422),
        ),
    );
    renderWithRouter(<SignupPage />);
    fireEvent.change(screen.getByLabelText("Organization name"), {
      target: { value: "Oyaro Labs" },
    });
    fireEvent.change(screen.getByLabelText("Work email"), {
      target: { value: "owner@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "a long test passphrase" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create free account" }));

    expect((await screen.findByRole("alert")).textContent).toContain("Disposable email addresses");
  });
});

describe("email verification", () => {
  it("submits the token from the verification link", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ status: "verified" }));
    vi.stubGlobal("fetch", fetchMock);
    renderWithRouter(<VerifyEmailPage />, ["/verify?token=verification-token"]);

    await screen.findByRole("link", { name: "Continue to sign in" });
    expect(screen.getByRole("status").textContent).toContain("Your email is verified");
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/auth/verify",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ token: "verification-token" }),
      }),
    );
    expect(screen.getByRole("link", { name: "Continue to sign in" })).toBeTruthy();
  });

  it("shows a clear error for an expired verification link", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          jsonResponse({ detail: "Verification link is invalid or expired" }, 400),
        ),
    );
    renderWithRouter(<VerifyEmailPage />, ["/verify?token=expired-token"]);

    expect((await screen.findByRole("alert")).textContent).toContain("invalid or expired");
  });
});

describe("login", () => {
  it("displays the server's email-verification requirement", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(jsonResponse({ detail: "Verify your email before signing in" }, 403)),
    );
    renderWithRouter(<LoginPage />);
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "owner@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "a long test passphrase" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect((await screen.findByRole("alert")).textContent).toContain("Verify your email");
  });
});
