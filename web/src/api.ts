// Typed client for the Risk API. Relative URLs only (Vite proxy in dev, nginx in prod).

export type Level = "qizil" | "yashil";

export interface LotItem {
  deal_id: number;
  trade_id: number;
  lot_number: string;
  protocol_date: string;
  title: string;
  customer_name: string;
  customer_stir: string;
  winner_name: string;
  winner_stir: string;
  winner_masked: boolean;
  start_amount: number | null;
  contract_amount: number | null;
  n_participants: number | null;
  price_drop: number | null;
  risk_score: number;
  risk_level: Level;
  top_reason: string;
  has_protocol?: boolean;
}

export interface LotList {
  total: number;
  limit: number;
  offset: number;
  items: LotItem[];
}

export interface Overview {
  total_lots: number;
  red_count: number;
  red_share: number;
  total_amount: number;
  red_amount: number;
  red_threshold: number | null;
  date_min: string | null;
  date_max: string | null;
  n_customers: number;
  n_winners: number;
  by_year: { year: number; total: number; red: number; amount: number; red_amount: number }[];
  by_month: { month: string; total: number; red: number; red_amount: number; red_share: number }[];
  score_hist: { from: number; to: number; count: number }[];
  top_customers: { customer_name: string; customer_stir: string; red: number; red_amount: number; total: number }[];
  rule_hit_rates_red: { key: string; label: string; rate: number; count: number }[];
  top_red_lots: LotItem[];
  protocol_lots: number;
  protocol_bids: number;
}

export interface Bidder {
  rank: number | null;
  name: string;
  stir: string | null;
  node_id: string;
  price_total: number | null;
  price_no_vat: number | null;
  price_diff: number | null;
  tech_score: number | null;
  price_score: number | null;
  final_score: number | null;
  submitted_at: string | null;
  qualified: boolean | null;
  disqualify_reason: string | null;
  is_winner: boolean;
  is_reserve: boolean;
  hints: string[];
  has_signal: boolean;
  history: { bids: number; wins: number; second: number };
}

export interface LotDetail extends LotItem {
  reasons: string[];
  rules: { key: string; label: string; description: string; active: boolean }[];
  features: Record<string, number | null>;
  top_anomaly_feature: { key: string; label: string } | null;
  level_label: string;
  other_deals: { deal_id: number; winner_name: string; risk_score: number; risk_level: Level; contract_amount: number | null }[];
  protocol: {
    available: boolean;
    message?: string;
    bidders: Bidder[];
    protocol_datetime?: string | null;
    eval_method?: string | null;
    min_score?: number | null;
    commission_size?: number | null;
  };
  recommendation: { case: string; text: string; notes: string[] };
  disclaimer: string;
  sources: string[];
  lot_url: string;
}

export interface Company {
  id: string;
  stir: string | null;
  name: string;
  masked: boolean;
  is_person: boolean;
  roles: ("supplier" | "customer" | "bidder")[];
  supplier?: {
    wins: number;
    red_lots: number;
    amount: number;
    red_amount: number;
    avg_score: number;
    avg_price_drop: number;
    customers_served: number;
    first_date: string;
    last_date: string;
    top_customers: { customer_stir: string; customer_name: string; wins: number; red: number; amount: number }[];
    by_year: { year: number; wins: number; red: number }[];
    history: LotItem[];
  };
  customer?: {
    lots: number;
    red_lots: number;
    amount: number;
    red_amount: number;
    suppliers: number;
    top_suppliers: { winner_stir: string; winner_name: string; wins: number; share: number; red: number; amount: number }[];
    history: LotItem[];
  };
  bidder?: {
    protocols: number;
    wins: number;
    second: number;
    co_bidders: { node_id: string; name: string; count: number }[];
    trades: number[];
  };
  disclaimer: string;
}

export interface GraphNode {
  id: string;
  name: string;
  stir: string | null;
  masked: boolean;
  wins: number;
  protocol_wins: number;
  bids: number;
  red_lots: number;
  risk: boolean;
  community: number;
  degree: number;
  trades: number[];
  focus: boolean;
}

export interface GraphLink {
  source: string;
  target: string;
  weight: number;
  trades: number[];
}

export interface GraphData {
  nodes: GraphNode[];
  links: GraphLink[];
  focus: string[];
  message: string | null;
  stats: {
    nodes_total: number;
    links_total: number;
    communities: number;
    protocol_lots: number;
    truncated: boolean;
    shown_nodes: number;
    shown_links: number;
  };
}

export interface Routing {
  key: "supplier_supplier" | "customer_supplier";
  label: string;
  note: string;
}

export interface CommissionAction {
  ts: string;
  action: string;
  label: string;
  comment: string;
}

export interface ReviewView {
  status: string;
  status_label: string;
  assignee: string | null;
  urgent: boolean;
  comment: string;
  updated_at: string | null;
  updated_by: string | null;
  commission: CommissionAction[];
}

export interface QueueItem extends LotItem {
  hours_since: number;
  routing: Routing[];
  review: ReviewView;
  slot: "today" | "waiting" | null;
  overdue: boolean;
}

export interface AuditEntry {
  ts: string;
  actor: string;
  action: string;
  trade_id: number | null;
  details: string;
}

export interface Settings {
  staff: number;
  per_day: number;
  sla_hours: number;
}

export interface Queue {
  now: string;
  window_days: number | null;
  settings: Settings;
  statuses: { key: string; label: string }[];
  kpis: {
    awaiting: number;
    red: number;
    open_red: number;
    queue_today: number;
    waiting: number;
    capacity: number;
    overdue: number;
    reviewed_count: number;
    reviewed_amount: number;
    stopped_count: number;
    stopped_amount: number;
    pre_contract_total: number;
    unscored: number;
    new_today: number;
  };
  chart: { date: string; red: number; total: number; capacity: number }[];
  total: number;
  limit: number;
  offset: number;
  items: QueueItem[];
  audit: AuditEntry[];
  disclaimer: string;
  state_path: string;
}

export interface CommissionLot extends LotItem {
  committee_review: boolean;
}

export interface CommissionReport extends LotItem {
  mode: "signals" | "committee_review" | "green";
  reasons: string[];
  rules: { key: string; label: string; description: string; active: boolean }[];
  protocol: LotDetail["protocol"];
  recommendation: { text: string; notes: string[] };
  routing: Routing[];
  commission_actions: CommissionAction[];
  disclaimer: string;
  sources: string[];
  lot_url: string;
}

export type NodeType = "supplier" | "customer" | "category" | "region";
export type EdgeType = "contract" | "cobid" | "handoff" | "sells" | "located";

export interface NetNode {
  id: string;
  type: NodeType;
  label: string;
  risk_score: number;
  risk_level: Level;
  cluster: number;
  size: number;
  pagerank: number;
  betweenness: number;
  stir?: string | null;
  masked?: boolean;
}

export interface NetLink {
  source: string;
  target: string;
  type: EdgeType;
  weight: number;
}

export interface NetGraph {
  nodes: NetNode[];
  links: NetLink[];
  metrics: { nodes: number; edges: number; clusters: number; density: number; total_nodes?: number; total_edges?: number };
  center?: string;
  source?: string;
}

export interface NetProfile extends NetNode {
  metrics?: { pagerank?: number; betweenness?: number; degree?: number; lots?: number; contract_amount?: number; red_lots?: number };
  radar?: { axis: string; value: number; key?: string }[];
  partners?: { id: string; type: NodeType; label: string; weight: number; edge_type: EdgeType; risk_level?: Level }[];
  nearest_clusters?: { cluster: number; size: number; shared_links: number }[];
  timeline?: { month: string; amount: number; lots?: number; red?: number }[];
  last_lots?: {
    trade_id: number;
    deal_id?: number;
    lot_number: string;
    protocol_date: string;
    title: string;
    contract_amount: number | null;
    risk_score: number;
    risk_level: Level;
    counterparty?: string;
    top_reason?: string;
  }[];
  disclaimer?: string;
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

type Params = Record<string, string | number | undefined | null>;

export function buildUrl(path: string, params: Params = {}, mask?: boolean): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== "") sp.set(k, String(v));
  }
  if (mask !== undefined) sp.set("mask", mask ? "1" : "0");
  const qs = sp.toString();
  return `/api${path}${qs ? `?${qs}` : ""}`;
}

async function get<T>(path: string, params: Params, mask: boolean, signal?: AbortSignal): Promise<T> {
  const res = await fetch(buildUrl(path, params, mask), { signal, headers: { Accept: "application/json" } });
  if (!res.ok) {
    let msg = res.statusText;
    try {
      const j = await res.json();
      if (j && typeof j.detail === "string") msg = j.detail;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, msg);
  }
  return (await res.json()) as T;
}

export interface LotQuery {
  level?: string;
  q?: string;
  customer_stir?: string;
  winner_stir?: string;
  date_from?: string;
  date_to?: string;
  min_score?: string;
  sort?: string;
  order?: string;
  limit?: number;
  offset?: number;
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`/api${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    let msg = res.statusText;
    try {
      const j = await res.json();
      if (j && typeof j.detail === "string") msg = j.detail;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, msg);
  }
  return (await res.json()) as T;
}

export const api = {
  overview: (mask: boolean, s?: AbortSignal) => get<Overview>("/stats/overview", {}, mask, s),
  lots: (q: LotQuery, mask: boolean, s?: AbortSignal) => get<LotList>("/lots", { ...q }, mask, s),
  lot: (tradeId: string, dealId: string | null, mask: boolean, s?: AbortSignal) =>
    get<LotDetail>(`/lots/${encodeURIComponent(tradeId)}`, { deal_id: dealId }, mask, s),
  company: (id: string, mask: boolean, s?: AbortSignal) =>
    get<Company>(`/companies/${encodeURIComponent(id)}`, {}, mask, s),
  graph: (p: { trade_id?: string | null; company?: string | null; min_weight?: number }, mask: boolean, s?: AbortSignal) =>
    get<GraphData>("/graph", p, mask, s),
  queue: (p: { window: number; level?: string; status?: string; limit: number; offset: number }, mask: boolean, s?: AbortSignal) =>
    get<Queue>("/nazorat", p, mask, s),
  saveSettings: (actor: string, st: Settings) => post<Settings>("/review/settings", { actor, ...st }),
  saveReview: (
    tradeId: number,
    actor: string,
    patch: { status?: string; assignee?: string | null; urgent?: boolean; comment?: string; clear_assignee?: boolean },
  ) => post<unknown>(`/review/${tradeId}`, { actor, ...patch }),
  komCustomers: (mask: boolean, s?: AbortSignal) =>
    get<{ customers: { customer_stir: string; customer_name: string; lots: number; red: number }[] }>("/komissiya/customers", {}, mask, s),
  komLots: (stir: string, mask: boolean, s?: AbortSignal) =>
    get<{ lots: CommissionLot[] }>("/komissiya/lots", { customer_stir: stir }, mask, s),
  komReport: (tradeId: string, dealId: string | null, mask: boolean, s?: AbortSignal) =>
    get<CommissionReport>(`/komissiya/report/${encodeURIComponent(tradeId)}`, { deal_id: dealId }, mask, s),
  komAction: (tradeId: number, action: string, comment: string) =>
    post<CommissionAction>(`/komissiya/action/${tradeId}`, { action, comment }),
  network: (
    p: { types?: string; risk?: string; min_weight?: number; cluster?: number; limit_nodes?: number },
    mask: boolean,
    s?: AbortSignal,
  ) => get<NetGraph>("/network", p, mask, s),
  netNode: (id: string, mask: boolean, s?: AbortSignal) => get<NetProfile>(`/network/node/${encodeURIComponent(id)}`, {}, mask, s),
  netEgo: (id: string, depth: number, mask: boolean, s?: AbortSignal) =>
    get<NetGraph>(`/network/ego/${encodeURIComponent(id)}`, { depth }, mask, s),
  csvUrl: (q: LotQuery, mask: boolean) => buildUrl("/export/lots.csv", { ...q, limit: 20000, offset: undefined }, mask),
  pdfUrl: (tradeId: number | string, dealId: number | null, mask: boolean) =>
    buildUrl(`/report/${tradeId}.pdf`, { deal_id: dealId }, mask),
};
