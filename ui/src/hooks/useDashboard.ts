import { useEffect, useState } from "react";
import { apiDashboard, type DashboardEvent } from "../api_client/apiDashboard";

export function useDashboard() {
  const [events, setEvents] = useState<DashboardEvent[]>([]);
  const [status, setStatus] = useState("Checking API...");

  useEffect(() => {
    let active = true;

    apiDashboard
      .checkHealth()
      .then(() => {
        if (active) setStatus("Connected");
      })
      .catch(() => {
        if (active) setStatus("Disconnected");
      });

    apiDashboard
      .getEvents()
      .then((response) => {
        if (active) setEvents(response);
      })
      .catch(() => {
        if (active) setEvents([]);
      });

    return () => {
      active = false;
    };
  }, []);

  return { events, status };
}
