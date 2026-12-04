import { apiClient } from "./apiClient";

export type DashboardEvent = {
  tenant_id: string;
  event_name: string;
  event_time: string;
};

export const apiDashboard = {
  async checkHealth(): Promise<void> {
    await apiClient.get("/healthz");
  },

  async getEvents(): Promise<DashboardEvent[]> {
    const response = await apiClient.get<DashboardEvent[]>("/api/events");
    return response.data;
  },
};
