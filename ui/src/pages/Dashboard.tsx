import { useNavigate } from "react-router-dom";
import { Feedback } from "../components/auth/Feedback";
import { useLogout } from "../hooks/useAuth";
import { useDashboard } from "../hooks/useDashboard";

export function Dashboard() {
  const { events, status } = useDashboard();
  const navigate = useNavigate();
  const { error, isSubmitting, logout } = useLogout();

  async function handleLogout() {
    if (await logout()) {
      navigate("/login", { replace: true });
    }
  }

  return (
    <main className="font-sans p-8">
      <div className="flex items-center justify-between gap-4">
        <h1>Platform Dashboard</h1>
        <button
          type="button"
          onClick={handleLogout}
          disabled={isSubmitting}
          className="rounded-lg border border-slate-700 px-3 py-2 text-sm text-slate-200 hover:border-cyan-400 disabled:opacity-60"
        >
          {isSubmitting ? "Signing out..." : "Sign out"}
        </button>
      </div>
      <Feedback error={error} />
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
