type FeedbackProps = {
  error: string;
  success?: string;
};

export function Feedback({ error, success }: FeedbackProps) {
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
