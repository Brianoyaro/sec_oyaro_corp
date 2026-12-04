import { useEffect, useState } from "react";
import { LoginPage, SignupPage, VerifyEmailPage } from "./AuthPages";

const API = import.meta.env.VITE_API_URL ?? "";

type Event = {
  tenant_id: string;
  event_name: string;
  event_time: string;
};

export default function App() {
  if (window.location.pathname === "/signup") return <SignupPage />;
  if (window.location.pathname === "/verify") return <VerifyEmailPage />;
  if (window.location.pathname === "/login") return <LoginPage />;

  return <Dashboard />;
}

function Dashboard() {
  const [events, setEvents] = useState<Event[]>([]);
  const [status, setStatus] = useState("Checking API...");

  useEffect(() => {
    fetch(`${API}/healthz`)
      .then((r) => {
        if (!r.ok) throw new Error("API unavailable");
        return r.json();
      })
      .then(() => setStatus("Connected"))
      .catch(() => setStatus("Disconnected"));

    fetch(`${API}/api/events`)
      .then((r) => r.json())
      .then(setEvents)
      .catch(() => setEvents([]));
  }, []);

  return (
    <main className="font-sans p-8">
      <h1>Platform Dashboard</h1>
      <p>
        API status: <strong>{status}</strong>
      </p>
      <h2>Recent events</h2>

      {events.length === 0 ? (
        <p>No events found. Run make seed to load demo data.</p>
      ) : (
        <table cellPadding={10}>
          <thead>
            <tr>
              <th>Tenant</th>
              <th>Event</th>
              <th>Time (UTC)</th>
            </tr>
          </thead>
          <tbody>
            {events.map((event, index) => (
              <tr key={`${event.tenant_id}-${index}`}>
                <td>{event.tenant_id}</td>
                <td>{event.event_name}</td>
                <td>{new Date(event.event_time).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </main>
  );
}
