import { uz } from "../i18n/uz";

/** Muted chip with the VM-653 risk-indicator reference (Cabinet of Ministers resolution No. 653, 01.12.2026). */
export default function LegalRef({ code }: { code?: string }) {
  if (!code) return null;
  return (
    <span
      title={uz.legal.tooltip}
      aria-label={`${code}. ${uz.legal.tooltip}`}
      className="ml-1.5 inline-flex items-center whitespace-nowrap rounded-full border border-line px-2 py-0.5 align-middle text-xs font-medium text-muted"
    >
      {code}
    </span>
  );
}
