import { Link, useSearchParams } from "react-router-dom";
import { AuthLayout } from "../components/auth/AuthLayout";
import { Feedback } from "../components/auth/Feedback";
import { useVerifyEmail } from "../hooks/useAuth";

export function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token");
  const { error, success, loading } = useVerifyEmail(token);
  const message = error;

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
