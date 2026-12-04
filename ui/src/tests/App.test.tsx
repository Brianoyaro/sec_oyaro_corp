/** @vitest-environment jsdom */
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../pages/App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState({}, "", "/");
});

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    headers: { "Content-Type": "application/json" },
    status,
  });
}

describe("App", () => {
  it("shows loading status and displays events when the API responds", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse({ status: "healthy" }))
      .mockResolvedValueOnce(
        jsonResponse([
          {
            tenant_id: "tenant-123",
            event_name: "user.signup",
            event_time: "2026-12-02T10:00:00Z",
          },
        ]),
      );
    vi.stubGlobal("fetch", fetchMock);

    render(<App />);

    expect(screen.getByText("Checking API...")).toBeTruthy();
    expect(await screen.findByText("Connected")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Platform Dashboard" })).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Recent events" })).toBeTruthy();
    expect(screen.getByText("tenant-123")).toBeTruthy();
    expect(screen.getByText("user.signup")).toBeTruthy();
    // expect(fetchMock).toHaveBeenNthCalledWith(1, "http://localhost:8000/healthz");
    // expect(fetchMock).toHaveBeenNthCalledWith(2, "http://localhost:8000/api/events");

    expect(fetchMock).toHaveBeenNthCalledWith(1, "/healthz");
    expect(fetchMock).toHaveBeenNthCalledWith(2, "/api/events");
  });

  it("shows disconnected status and the empty state when the health check fails", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse({ detail: "unavailable" }, 503))
      .mockResolvedValueOnce(jsonResponse([]));
    vi.stubGlobal("fetch", fetchMock);

    render(<App />);

    expect(await screen.findByText("Disconnected")).toBeTruthy();
    expect(screen.getByText("No events found. Run make seed to load demo data.")).toBeTruthy();
  });

  it("shows the empty state when loading events fails", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse({ status: "healthy" }))
      .mockRejectedValueOnce(new Error("events unavailable"));
    vi.stubGlobal("fetch", fetchMock);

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
