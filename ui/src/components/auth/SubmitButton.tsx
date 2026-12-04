import type { ReactNode } from "react";

type SubmitButtonProps = {
  children: ReactNode;
  disabled: boolean;
};

export function SubmitButton({ children, disabled }: SubmitButtonProps) {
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
