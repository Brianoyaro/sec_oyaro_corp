import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AuthLayout } from "../components/auth/AuthLayout";
import { Feedback } from "../components/auth/Feedback";
import { Field } from "../components/auth/Field";
import { SubmitButton } from "../components/auth/SubmitButton";
import { useLogin } from "../hooks/useAuth";
import { loginSchema } from "../schemas/auth";

export function LoginPage() {
  const navigate = useNavigate();
  const [validationError, setValidationError] = useState("");
  const { error, success, isSubmitting, clearFeedback, submitLogin } = useLogin();

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setValidationError("");
    clearFeedback();

    const formData = new FormData(event.currentTarget);
    const validation = loginSchema.safeParse({
      email: formData.get("email"),
      password: formData.get("password"),
    });
    if (!validation.success) {
      setValidationError(validation.error.issues[0]?.message ?? "Check your sign-in details.");
      return;
    }

    if (await submitLogin(validation.data)) {
      navigate("/", { replace: true });
    }
  }

  return (
    <AuthLayout title="Welcome back" description="Sign in to your Sec Oyaro account.">
      <form className="space-y-5" onSubmit={submit} noValidate>
        <Field id="email" label="Email" type="email" autoComplete="email" />
        <Field id="password" label="Password" type="password" autoComplete="current-password" />
        <Feedback error={validationError || error} success={success} />
        <SubmitButton disabled={isSubmitting}>
          {isSubmitting ? "Signing in..." : "Sign in"}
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
