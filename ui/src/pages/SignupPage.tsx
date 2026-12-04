import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { AuthLayout } from "../components/auth/AuthLayout";
import { Feedback } from "../components/auth/Feedback";
import { Field } from "../components/auth/Field";
import { SubmitButton } from "../components/auth/SubmitButton";
import { useSignup } from "../hooks/useAuth";
import { signupSchema } from "../schemas/auth";

export function SignupPage() {
  const [validationError, setValidationError] = useState("");
  const { error, success, isSubmitting, clearFeedback, submitSignup } = useSignup();

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setValidationError("");
    clearFeedback();

    const formData = new FormData(event.currentTarget);
    const validation = signupSchema.safeParse({
      tenant_name: formData.get("tenant_name"),
      email: formData.get("email"),
      password: formData.get("password"),
    });
    if (!validation.success) {
      setValidationError(
        validation.error.issues[0]?.message ?? "Check your details and try again.",
      );
      return;
    }

    await submitSignup(validation.data);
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
        <Feedback error={validationError || error} success={success} />
        <SubmitButton disabled={isSubmitting}>
          {isSubmitting ? "Creating account..." : "Create free account"}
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
