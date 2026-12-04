import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { AuthLayout } from "../components/auth/AuthLayout";
import { Feedback } from "../components/auth/Feedback";
import { Field } from "../components/auth/Field";
import { SubmitButton } from "../components/auth/SubmitButton";
import { API, loginSchema, type AuthResponse } from "../schemas/auth";

export function LoginPage() {
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");

    const formData = new FormData(event.currentTarget);
    const validation = loginSchema.safeParse({
      email: formData.get("email"),
      password: formData.get("password"),
    });
    if (!validation.success) {
      setError(validation.error.issues[0]?.message ?? "Check your sign-in details.");
      return;
    }

    setSubmitting(true);
    try {
      const response = await fetch(`${API}/api/auth/login`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(validation.data),
      });
      const body = (await response.json()) as AuthResponse;
      if (!response.ok) {
        setError(body.detail ?? "We couldn't sign you in.");
        return;
      }
      setSuccess("Signed in successfully.");
    } catch {
      setError("The service could not be reached. Check your connection and try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout title="Welcome back" description="Sign in to your Sec Oyaro account.">
      <form className="space-y-5" onSubmit={submit} noValidate>
        <Field id="email" label="Email" type="email" autoComplete="email" />
        <Field id="password" label="Password" type="password" autoComplete="current-password" />
        <Feedback error={error} success={success} />
        <SubmitButton disabled={submitting}>
          {submitting ? "Signing in..." : "Sign in"}
        </SubmitButton>
      </form>
      <p className="mt-6 text-center text-sm text-slate-400">
        New to Sec Oyaro?{" "}
        <Link to="/signup" className="font-medium text-cyan-300 hover:text-cyan-200">
          Create an account
        </Link>
      </p>
    </AuthLayout>
  );
}
