import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AuthLayout } from "../components/auth/AuthLayout";
import { Feedback } from "../components/auth/Feedback";
import { API, type AuthResponse } from "../schemas/auth";

export function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(Boolean(token));

  useEffect(() => {
    if (!token) {
      return;
    }

    let active = true;
    fetch(`${API}/api/auth/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token }),
    })
      .then(async (response) => {
        const body = (await response.json()) as AuthResponse;
        if (!response.ok)
          throw new Error(body.detail ?? "This verification link is invalid or expired.");
        if (active) setSuccess("Your email is verified. You can now sign in.");
      })
      .catch((reason: unknown) => {
        if (active) {
          setError(
            reason instanceof Error
              ? reason.message
              : "The service could not be reached. Try opening the link again.",
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [token]);

  const message = error || (!token ? "This verification link is missing its token." : "");

  return (
    <AuthLayout
      title="Verify your email"
      description="Confirm your email address to activate your account."
    >
      {loading ? (
        <p role="status" className="text-sm text-slate-300">
          Verifying your email...
        </p>
      ) : (
        <Feedback error={message} success={success} />
      )}
      {success && (
        <Link
          to="/login"
          className="mt-5 block w-full rounded-lg bg-cyan-300 px-4 py-3 text-center text-sm font-semibold text-slate-950 hover:bg-cyan-200"
        >
          Continue to sign in
        </Link>
      )}
      {message && (
        <Link to="/signup" className="mt-5 block text-center text-sm font-medium text-cyan-300">
          Create a new account
        </Link>
      )}
    </AuthLayout>
  );
}
