import { Link } from "react-router-dom";
import { api } from "../api";
import { uz } from "../i18n/uz";
import { useApi } from "../useApi";

/** "View refusal group" button, shown only when the firm belongs to a refusal-chain group. */
export default function GroupLink({ firm, block = false }: { firm: string | null | undefined; block?: boolean }) {
  const { data } = useApi((s) => (firm ? api.groupOfFirm(firm, s) : Promise.resolve({ group_id: null })), `gof-${firm}`);
  if (!data?.group_id) return null;
  return (
    <Link
      to={`/guruh/${data.group_id}`}
      className={`${block ? "flex w-full" : "inline-flex"} h-11 items-center justify-center rounded-md border border-line-strong bg-surface px-4 text-[15px] font-semibold hover:bg-surface-hover`}
    >
      {uz.guruh.open} ({data.group_id})
    </Link>
  );
}
