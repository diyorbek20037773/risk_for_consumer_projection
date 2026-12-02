import { useState, type ReactNode } from "react";
import { uz } from "../i18n/uz";

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`skeleton ${className}`} aria-hidden />;
}

export function LoadingBlock({ rows = 5, label = uz.common.loading }: { rows?: number; label?: string }) {
  return (
    <div role="status" aria-live="polite" className="space-y-3 py-2">
      <span className="sr-only">{label}</span>
      {Array.from({ length: rows }, (_, i) => (
        <Skeleton key={i} className="h-10 w-full" />
      ))}
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: Error | null; onRetry?: () => void }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(`${error?.name ?? "Error"}: ${error?.message ?? ""} (${window.location.href})`);
      setCopied(true);
    } catch {
      /* clipboard unavailable */
    }
  };
  return (
    <div role="alert" className="rounded-lg border border-line bg-surface p-6">
      <p className="font-semibold text-ink">{uz.common.error}</p>
      <p className="mt-1 text-muted">{uz.common.errorHint}</p>
      <div className="mt-4 flex flex-wrap gap-2">
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="inline-flex h-11 items-center rounded-md bg-accent-solid px-4 font-semibold text-on-accent hover:bg-accent-solid-hover"
          >
            {uz.common.retry}
          </button>
        )}
        {error && (
          <button
            type="button"
            onClick={copy}
            className="inline-flex h-11 items-center rounded-md px-4 font-semibold text-accent hover:bg-accent-soft"
          >
            {copied ? uz.common.copied : uz.common.copyError}
          </button>
        )}
      </div>
    </div>
  );
}

export function EmptyState({ title, hint, action }: { title: string; hint?: string; action?: ReactNode }) {
  return (
    <div className="rounded-lg border border-dashed border-line-strong bg-surface px-6 py-10 text-center">
      <p className="font-semibold text-ink">{title}</p>
      {hint && <p className="mx-auto mt-1 max-w-prose text-muted">{hint}</p>}
      {action && <div className="mt-4 flex justify-center">{action}</div>}
    </div>
  );
}
