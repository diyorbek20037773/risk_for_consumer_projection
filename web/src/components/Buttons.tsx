import { Link } from "react-router-dom";
import type { ReactNode } from "react";

const base =
  "inline-flex h-11 items-center justify-center gap-2 whitespace-nowrap rounded-md px-4 text-[15px] font-semibold";
const styles = {
  primary: `${base} bg-accent-solid text-on-accent hover:bg-accent-solid-hover`,
  secondary: `${base} border border-line-strong bg-surface text-ink hover:bg-canvas`,
  ghost: `${base} text-accent hover:bg-accent-soft`,
};

type Variant = keyof typeof styles;

export function ButtonLink({ to, children, variant = "secondary" }: { to: string; children: ReactNode; variant?: Variant }) {
  return (
    <Link to={to} className={styles[variant]}>
      {children}
    </Link>
  );
}

export function ExternalButton({
  href,
  children,
  variant = "secondary",
  download,
}: {
  href: string;
  children: ReactNode;
  variant?: Variant;
  download?: boolean;
}) {
  return (
    <a
      href={href}
      className={styles[variant]}
      target={download ? undefined : "_blank"}
      rel="noopener noreferrer"
      download={download || undefined}
    >
      {children}
    </a>
  );
}

export function Button({
  onClick,
  children,
  variant = "secondary",
  disabled,
}: {
  onClick?: () => void;
  children: ReactNode;
  variant?: Variant;
  disabled?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={`${styles[variant]} disabled:cursor-not-allowed disabled:opacity-50`}
    >
      {children}
    </button>
  );
}
