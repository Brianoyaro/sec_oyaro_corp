/** @vitest-environment jsdom */
import { AxiosError, AxiosHeaders, type AxiosResponse } from "axios";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiClient } from "../api_client/apiClient";
import App from "../pages/App";
import { useAuthStore } from "../store/authStore";

beforeEach(() => {
  useAuthStore.setState({ tenant: null, isAuthenticated: false, status: "checking" });
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  useAuthStore.getState().clearSession();
  window.history.replaceState({}, "", "/");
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

function currentSessionResponse() {
  return axiosResponse({
    status: "authenticated",
    tenant: { id: "tenant-123", name: "Oyaro Labs" },
  });
}

function unauthorizedError() {
  return new AxiosError(
    "Unauthorized",
    undefined,
    undefined,
    undefined,
    axiosResponse({ detail: "Authentication required" }, 401),
  );
}

describe("App", () => {
  it("shows loading status and displays events when the API responds", async () => {
    const getMock = vi
      .spyOn(apiClient, "get")
      .mockResolvedValueOnce(currentSessionResponse())
      .mockResolvedValueOnce(axiosResponse({ status: "healthy" }))
      .mockResolvedValueOnce(
        axiosResponse([
          {
            tenant_id: "tenant-123",
            event_name: "user.signup",
            event_time: "2026-12-02T10:00:00Z",
          },
        ]),
      );

    render(<App />);

    expect(screen.getByRole("status").textContent).toContain("Checking your session");
    expect(await screen.findByText("Connected")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Platform Dashboard" })).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Recent events" })).toBeTruthy();
    expect(screen.getByText("tenant-123")).toBeTruthy();
    expect(screen.getByText("user.signup")).toBeTruthy();

    expect(getMock).toHaveBeenNthCalledWith(1, "/api/auth/session");
    expect(getMock).toHaveBeenNthCalledWith(2, "/healthz");
    expect(getMock).toHaveBeenNthCalledWith(3, "/api/events");
  });

  it("shows disconnected status and the empty state when the health check fails", async () => {
    vi.spyOn(apiClient, "get")
      .mockResolvedValueOnce(currentSessionResponse())
      .mockRejectedValueOnce(new Error("unavailable"))
      .mockResolvedValueOnce(axiosResponse([]));

    render(<App />);

    expect(await screen.findByText("Disconnected")).toBeTruthy();
    expect(screen.getByText("No events found. Run make seed to load demo data.")).toBeTruthy();
  });

  it("shows the empty state when loading events fails", async () => {
    vi.spyOn(apiClient, "get")
      .mockResolvedValueOnce(currentSessionResponse())
      .mockResolvedValueOnce(axiosResponse({ status: "healthy" }))
      .mockRejectedValueOnce(new Error("events unavailable"));

    render(<App />);

    expect(await screen.findByText("Connected")).toBeTruthy();
    await waitFor(() => {
      expect(screen.getByText("No events found. Run make seed to load demo data.")).toBeTruthy();
    });
  });

  it("uses the signup route instead of rendering the dashboard", () => {
    vi.spyOn(apiClient, "get").mockRejectedValueOnce(unauthorizedError());
    window.history.replaceState({}, "", "/signup");

    render(<App />);

    expect(screen.getByRole("heading", { name: "Create your account" })).toBeTruthy();
  });

  it("redirects to login when the session cookie is not valid", async () => {
    vi.spyOn(apiClient, "get").mockRejectedValueOnce(unauthorizedError());

    render(<App />);

    expect(await screen.findByRole("heading", { name: "Welcome back" })).toBeTruthy();
  });

  it("revokes the session and returns to login after sign out", async () => {
    vi.spyOn(apiClient, "get")
      .mockResolvedValueOnce(currentSessionResponse())
      .mockResolvedValueOnce(axiosResponse({ status: "healthy" }))
      .mockResolvedValueOnce(axiosResponse([]));
    const postMock = vi
      .spyOn(apiClient, "post")
      .mockResolvedValue(axiosResponse({ status: "signed_out" }));

    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));

    expect(await screen.findByRole("heading", { name: "Welcome back" })).toBeTruthy();
    expect(postMock).toHaveBeenCalledWith("/api/auth/logout");
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });
});
