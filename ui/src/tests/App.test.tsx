/** @vitest-environment jsdom */
import { AxiosHeaders, type AxiosResponse } from "axios";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiClient } from "../api_client/apiClient";
import App from "../pages/App";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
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

describe("App", () => {
  it("shows loading status and displays events when the API responds", async () => {
    const getMock = vi
      .spyOn(apiClient, "get")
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

    expect(screen.getByText("Checking API...")).toBeTruthy();
    expect(await screen.findByText("Connected")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Platform Dashboard" })).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Recent events" })).toBeTruthy();
    expect(screen.getByText("tenant-123")).toBeTruthy();
    expect(screen.getByText("user.signup")).toBeTruthy();

    expect(getMock).toHaveBeenNthCalledWith(1, "/healthz");
    expect(getMock).toHaveBeenNthCalledWith(2, "/api/events");
  });

  it("shows disconnected status and the empty state when the health check fails", async () => {
    vi.spyOn(apiClient, "get")
      .mockRejectedValueOnce(new Error("unavailable"))
      .mockResolvedValueOnce(axiosResponse([]));

    render(<App />);

    expect(await screen.findByText("Disconnected")).toBeTruthy();
    expect(screen.getByText("No events found. Run make seed to load demo data.")).toBeTruthy();
  });

  it("shows the empty state when loading events fails", async () => {
    vi.spyOn(apiClient, "get")
      .mockResolvedValueOnce(axiosResponse({ status: "healthy" }))
      .mockRejectedValueOnce(new Error("events unavailable"));

    render(<App />);

    expect(await screen.findByText("Connected")).toBeTruthy();
    await waitFor(() => {
      expect(screen.getByText("No events found. Run make seed to load demo data.")).toBeTruthy();
    });
  });

  it("uses the signup route instead of rendering the dashboard", () => {
    window.history.replaceState({}, "", "/signup");

    render(<App />);

    expect(screen.getByRole("heading", { name: "Create your account" })).toBeTruthy();
  });
});
