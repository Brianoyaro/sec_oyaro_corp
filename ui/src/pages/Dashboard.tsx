import { useDashboard } from "../hooks/useDashboard";

export function Dashboard() {
  const { events, status } = useDashboard();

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
