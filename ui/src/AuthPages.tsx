import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { z } from "zod";

const API = import.meta.env.VITE_API_URL ?? "";

const signupSchema = z.object({
  tenant_name: z.string().trim().min(1, "Enter your organization name").max(120),
  email: z.email("Enter a valid email address").max(254),
  password: z.string().min(12, "Use at least 12 characters").max(128),
});

const loginSchema = z.object({
  email: z.email("Enter a valid email address").max(254),
  password: z.string().min(1, "Enter your password"),
});

type AuthResponse = {
  detail?: string;
};

function AuthLayout({
  children,
  title,
  description,
}: {
  children: ReactNode;
  title: string;
  description: string;
}) {
  return (
    <main className="min-h-screen bg-slate-950 px-4 py-10 text-slate-100 sm:py-16">
      <div className="mx-auto w-full max-w-md">
        <a href="/" className="text-sm font-semibold tracking-wide text-cyan-300">
          SEC OYARO <span className="text-slate-500">/ SERVER SECURITY</span>
        </a>
        <section className="mt-8 rounded-2xl border border-slate-800 bg-slate-900/80 p-6 shadow-2xl shadow-cyan-950/20 sm:p-8">
          <div className="mb-7">
            <p className="mb-3 text-xs font-semibold uppercase tracking-[0.2em] text-cyan-300">
              Free plan
            </p>
            <h1 className="text-2xl font-semibold tracking-tight text-white">{title}</h1>
            <p className="mt-2 text-sm leading-6 text-slate-400">{description}</p>
          </div>
          {children}
        </section>
      </div>
    </main>
  );
}

function Feedback({ error, success }: { error: string; success?: string }) {
  if (error) {
    return (
      <p
        role="alert"
        className="rounded-lg border border-rose-900 bg-rose-950/60 p-3 text-sm text-rose-200"
      >
        {error}
      </p>
    );
  }
  if (success) {
    return (
      <p
        role="status"
        className="rounded-lg border border-emerald-900 bg-emerald-950/60 p-3 text-sm text-emerald-200"
      >
        {success}
      </p>
    );
  }
  return null;
}

function Field({
  id,
  label,
  type = "text",
  autoComplete,
}: {
  id: string;
  label: string;
  type?: string;
  autoComplete?: string;
}) {
  return (
    <label htmlFor={id} className="block text-sm font-medium text-slate-200">
      {label}
      <input
        id={id}
        name={id}
        type={type}
        autoComplete={autoComplete}
        required
        className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-white outline-none transition placeholder:text-slate-600 focus:border-cyan-400 focus:ring-2 focus:ring-cyan-400/20"
      />
    </label>
  );
}

function SubmitButton({ children, disabled }: { children: ReactNode; disabled: boolean }) {
  return (
    <button
      type="submit"
      disabled={disabled}
      className="w-full rounded-lg bg-cyan-300 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-200 disabled:cursor-wait disabled:opacity-60"
    >
      {children}
    </button>
  );
}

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
        <a href="/login" className="font-medium text-cyan-300 hover:text-cyan-200">
          Sign in
        </a>
      </p>
    </AuthLayout>
  );
}

export function VerifyEmailPage() {
  const token = new URLSearchParams(window.location.search).get("token");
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
        <a
          href="/login"
          className="mt-5 block w-full rounded-lg bg-cyan-300 px-4 py-3 text-center text-sm font-semibold text-slate-950 hover:bg-cyan-200"
        >
          Continue to sign in
        </a>
      )}
      {message && (
        <a href="/signup" className="mt-5 block text-center text-sm font-medium text-cyan-300">
          Create a new account
        </a>
      )}
    </AuthLayout>
  );
}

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
        <a href="/signup" className="font-medium text-cyan-300 hover:text-cyan-200">
          Create an account
        </a>
      </p>
    </AuthLayout>
  );
}
