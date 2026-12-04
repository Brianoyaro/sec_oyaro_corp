/** @vitest-environment jsdom */
import { AxiosError, AxiosHeaders, type AxiosResponse } from "axios";
import type { ReactNode } from "react";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiClient } from "../api_client/apiClient";
import { LoginPage } from "../pages/LoginPage";
import { SignupPage } from "../pages/SignupPage";
import { VerifyEmailPage } from "../pages/VerifyEmailPage";
import { useAuthStore } from "../store/authStore";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  useAuthStore.getState().clearSession();
});

function axiosResponse<T>(data: T, status = 200): AxiosResponse<T> {
  return {
    data,
    status,
    statusText: "OK",
    headers: new AxiosHeaders(),
    config: { headers: new AxiosHeaders() },
  };
}

function renderWithRouter(ui: ReactNode, initialEntries = ["/"]) {
  return render(<MemoryRouter initialEntries={initialEntries}>{ui}</MemoryRouter>);
}

describe("signup", () => {
  it("validates fields and submits an account request", async () => {
    const postMock = vi
      .spyOn(apiClient, "post")
      .mockResolvedValue(axiosResponse({ status: "verification_required" }, 201));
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
    expect(postMock).not.toHaveBeenCalled();

    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "a long test passphrase" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create free account" }));

    expect((await screen.findByRole("status")).textContent).toContain("Check your inbox");
    await waitFor(() => {
      expect(postMock).toHaveBeenCalledWith("/api/auth/signup", {
        tenant_name: "Oyaro Labs",
        email: "owner@example.com",
        password: "a long test passphrase", // pragma: allowlist secret
      });
    });
  });

  it("surfaces API errors such as disposable-email rejection", async () => {
    vi.spyOn(apiClient, "post").mockRejectedValue(
      new AxiosError(
        "Unprocessable entity",
        undefined,
        undefined,
        undefined,
        axiosResponse({ detail: "Disposable email addresses are not allowed" }, 422),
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
    const postMock = vi
      .spyOn(apiClient, "post")
      .mockResolvedValue(axiosResponse({ status: "verified" }));
    renderWithRouter(<VerifyEmailPage />, ["/verify?token=verification-token"]);

    await screen.findByRole("link", { name: "Continue to sign in" });
    expect(screen.getByRole("status").textContent).toContain("Your email is verified");
    expect(postMock).toHaveBeenCalledTimes(1);
    expect(postMock).toHaveBeenCalledWith("/api/auth/verify", {
      token: "verification-token",
    });
    expect(screen.getByRole("link", { name: "Continue to sign in" })).toBeTruthy();
  });

  it("shows a clear error for an expired verification link", async () => {
    vi.spyOn(apiClient, "post").mockRejectedValue(
      new AxiosError(
        "Bad request",
        undefined,
        undefined,
        undefined,
        axiosResponse({ detail: "Verification link is invalid or expired" }, 400),
      ),
    );
    renderWithRouter(<VerifyEmailPage />, ["/verify?token=expired-token"]);

    expect((await screen.findByRole("alert")).textContent).toContain("invalid or expired");
  });

  it("explains when a verification link has no token", async () => {
    renderWithRouter(<VerifyEmailPage />, ["/verify"]);

    expect((await screen.findByRole("alert")).textContent).toContain("missing its token");
  });
});

describe("login", () => {
  it("displays the server's email-verification requirement", async () => {
    vi.spyOn(apiClient, "post").mockRejectedValue(
      new AxiosError(
        "Forbidden",
        undefined,
        undefined,
        undefined,
        axiosResponse({ detail: "Verify your email before signing in" }, 403),
      ),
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

  it("stores the authenticated tenant after login succeeds", async () => {
    vi.spyOn(apiClient, "post").mockResolvedValue(
      axiosResponse({
        status: "authenticated",
        tenant: { id: "tenant-123", name: "Oyaro Labs" },
      }),
    );
    renderWithRouter(<LoginPage />);
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "owner@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "a long test passphrase" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect((await screen.findByRole("status")).textContent).toContain("Signed in successfully");
    expect(useAuthStore.getState()).toMatchObject({
      tenant: { id: "tenant-123", name: "Oyaro Labs" },
      isAuthenticated: true,
    });
  });
});
