import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { AuthLayout } from "../components/auth/AuthLayout";
import { Feedback } from "../components/auth/Feedback";
import { Field } from "../components/auth/Field";
import { SubmitButton } from "../components/auth/SubmitButton";
import { API, signupSchema, type AuthResponse } from "../schemas/auth";

export function SignupPage() {
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");

    const formData = new FormData(event.currentTarget);
    const validation = signupSchema.safeParse({
      tenant_name: formData.get("tenant_name"),
      email: formData.get("email"),
      password: formData.get("password"),
    });
    if (!validation.success) {
      setError(validation.error.issues[0]?.message ?? "Check your details and try again.");
      return;
    }

    setSubmitting(true);
    try {
      const response = await fetch(`${API}/api/auth/signup`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(validation.data),
      });
      const body = (await response.json()) as AuthResponse;
      if (!response.ok) {
        setError(body.detail ?? "We couldn't create your account. Try again.");
        return;
      }
      setSuccess("Account created. Check your inbox for the email verification link.");
    } catch {
      setError("The service could not be reached. Check your connection and try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout
      title="Create your account"
      description="Start monitoring your servers on the Free plan. Verify your work email to get started."
    >
      <form className="space-y-5" onSubmit={submit} noValidate>
        <Field id="tenant_name" label="Organization name" autoComplete="organization" />
        <Field id="email" label="Work email" type="email" autoComplete="email" />
        <div>
          <Field id="password" label="Password" type="password" autoComplete="new-password" />
          <p className="mt-2 text-xs text-slate-500">Use at least 12 characters.</p>
        </div>
        <Feedback error={error} success={success} />
        <SubmitButton disabled={submitting}>
          {submitting ? "Creating account..." : "Create free account"}
        </SubmitButton>
      </form>
      <p className="mt-6 text-center text-sm text-slate-400">
        Already have an account?{" "}
        <Link to="/login" className="font-medium text-cyan-300 hover:text-cyan-200">
          Sign in
        </Link>
      </p>
    </AuthLayout>
  );
}
