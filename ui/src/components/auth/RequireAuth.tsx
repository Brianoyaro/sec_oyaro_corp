import type { ReactNode } from "react";
import { Navigate } from "react-router-dom";
import { useAuthStore } from "../../store/authStore";

type RequireAuthProps = {
  children: ReactNode;
};

export function RequireAuth({ children }: RequireAuthProps) {
  const status = useAuthStore((store) => store.status);

  if (status === "checking") {
    return (
      <main className="min-h-screen bg-slate-950 p-8 text-slate-100">
        <p role="status">Checking your session...</p>
      </main>
    );
  }

  if (status === "unavailable") {
    return (
      <main className="min-h-screen bg-slate-950 p-8 text-slate-100">
        <p role="alert">Unable to verify your session. Check your connection and reload.</p>
      </main>
    );
  }

  if (status === "unauthenticated") {
    return <Navigate to="/login" replace />;
  }

  return children;
}
