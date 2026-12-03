// Typed client for the Risk API. Relative URLs only (Vite proxy in dev, nginx in prod).
import { getLang } from "./i18n/uz";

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
  /** "pu" when the row has no lot-level reason and shows the AI pattern reason instead (Nazorat). */
  top_reason_source?: "pu";
  /** Model v2: number of point-carrying indicators that fired (qizil needs >= 2 and a place in the daily queue). */
  n_indicators?: number;
  queue_rank?: number | null;
  has_protocol?: boolean;
}

/** One row of a lot's points table (model v2, 100-point system). */
export interface ReasonItem {
  key: string;
  label: string;
  route: string;
  points: number;
  /** 0-point indicator shown as a reason only ("kuzatuvda"). */
  observed_only: boolean;
  text: string;
  check: string;
  vm653: string;
}

export interface IndicatorRow {
  key: string;
  label: string;
  points: number;
  weight: number | null;
  observed_only: boolean;
  route: string;
  route_label: string;
  vm653: string;
  source: string;
  fires: number;
}

export interface IndicatorsTable {
  items: IndicatorRow[];
  total_points: number;
  rule: string;
  score_label: string;
  score_hint: string;
  observed_note: string;
  source: string;
}

export interface MetricRange {
  mean: number;
  min: number;
  max: number;
}

export interface ScenarioMetrics {
  pr_auc: MetricRange;
  roc_auc: MetricRange;
  precision_at_k: MetricRange;
  recall_at_k: MetricRange;
}

export interface ScenarioLevel {
  faqat_ochiq_data: ScenarioMetrics;
  integratsiya_bilan: ScenarioMetrics;
  base_rate: number;
  coef: Record<string, number>;
  link_rates_pos: Record<string, number>;
  link_rates_neg: Record<string, number>;
}

/** SYNTHETIC integration scenario (ml/synthetic_integration.py). Never real accuracy, never on real lot cards. */
export interface ScenarioData {
  label: string;
  synthetic: true;
  n_lots: number;
  rate_a: number;
  rate_b: number;
  k_share: number;
  seeds: number[];
  levels: Record<string, Record<string, number>>;
  noise: Record<string, number>;
  results: Record<string, ScenarioLevel>;
}

/** Project status / MVP snapshot for the "Loyiha holati" page (GET /api/status, scripts/make_status.py). Aggregates only;
 * cell values are Uzbek. Optional fields are tolerated so a regenerated status.json never breaks the page. */
export interface StatusKpi {
  lots_total: number;
  red_total: number;
  red_share: number; // percent
  pre_contract_total: number;
  pre_contract_red: number;
  protocols_total: number;
  protocol_bids: number;
  icppa_lots: number;
  registry_firms: number;
  max_score: number;
  indicators_scored?: number;
  indicators_total?: number;
  capacity_per_day: number;
  date_from: string;
  date_to: string;
}
export interface StatusSource { manba: string; nima: string; qatorlar: number | null; davr: string; turi: string; holat: string }
export interface StatusCompetition { ishtirokchilar: string; lotlar: number; ulush: number; narx_pasayishi_mediana: number }
export interface StatusIndicator {
  indikator: string;
  yonalish: string;
  og_irlik_usuli: string;
  yonishlar: number | null;
  buyurtmachilar: number | null;
  og_irlik: number | null;
  ball: number;
  holat: string;
}
export interface StatusSplit { bosqich: string; label_y: string; qatorlar: number | null; bolinish: string; maqsad: string }
export interface StatusModel {
  toplam: string;
  sinov: string;
  model: string;
  pr_auc: number | null;
  roc_auc: number | null;
  precision: number | null;
  recall: number | null;
  f1: number | null;
  fpr: number | null;
  precision_at_10: number | null;
  kalit: string;
  /** Chance-level PR-AUC (positive share in the test folds), if the status file provides it. */
  tasodifiy?: number | null;
}
export interface StatusPu { model: string; pr_auc: number; roc_auc: number; tasodifiy: number }
export interface StatusPlacebo { signal: string; kuzatilgan: number; placebo_ortacha: number; p: number; buyurtmachilar: number; xulosa: string }
export interface StatusThreshold { qadam: string; qizil: number; shartnomagacha: number; muammo: string }
export interface StatusValidation {
  toplam: string;
  lotlar: number;
  qizil: number;
  ball_0_dan_katta: number;
  tasodifan_kutilgan_qizil: number;
  xulosa: string;
}
export interface StatusSynthetic {
  daraja: string;
  bugun_ochiq_data: number;
  minimal_4: number;
  barcha_integratsiyalar: number;
  recall_minimal_4: number;
  recall_barcha: number;
  tasodifiy: number;
}
export interface StatusRegistryTest { boglanish: string; real_ishlar_pct: number; nazorat_pct: number; real_n: string; nazorat_n: string }
export interface StatusTodo { vazifa: string; kim: string; muhimlik: string; holat: string }
export interface StatusMember { ism: string; rol: string; vazifa: string }
export interface ProjectStatus {
  kpi: StatusKpi[];
  sources: StatusSource[];
  competition: StatusCompetition[];
  indicators: StatusIndicator[];
  splits: StatusSplit[];
  models: StatusModel[];
  pu: StatusPu[];
  placebo: StatusPlacebo[];
  thresholds: StatusThreshold[];
  validation: StatusValidation[];
  synthetic: StatusSynthetic[];
  todo: StatusTodo[];
  team: StatusMember[];
  /** Open-registry link test: real cases vs control lots (case-control, preliminary). */
  registry_test?: StatusRegistryTest[];
  generated_at: string;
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
  /** Always null in model v2 (no score threshold). */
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
  totals_source: "totals.json" | "computed";
  model_note: string;
  baseline: boolean;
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
    start_amount?: number | null;
  };
  recommendation: { case: string; text: string; notes: string[] };
  verdict: string;
  reason_items: ReasonItem[];
  /** PU review-priority rank (never a probability). */
  pu: { available: boolean; top_pct: number | null; top: boolean; reasons: string[]; checks: string[]; n_scored?: number };
  checks_all: string[];
  pair: PairHistory;
  decorative_signal: boolean;
  red_threshold: number | null;
  n_indicators: number;
  queue_rank: number | null;
  /** Protocol formed, contract not signed yet. */
  pre_contract: boolean;
  score_label: string;
  score_hint: string;
  observed_note: string;
  model_version: string;
  review: { status: string; status_label: string; commission_last: CommissionAction | null };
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
  ai_tag: boolean;
  pu_top_pct: number | null;
  /** Referred by the customer's commission ("Raqobat qo'mitasiga murojaat"); stays on top until closed. */
  from_commission: boolean;
  referred_at: string | null;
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
    ai: number;
    from_commission: number;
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
    totals_source?: string;
    sample?: boolean;
    pre_contract_red?: number;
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

/** Supplier–supplier indicator (bid-level only). The commission never receives the overall risk score. */
export interface SsIndicator {
  available: boolean;
  level: "strong" | "some" | "none" | "noprot";
  label: string;
  count: number;
  total: number;
  score?: number | null;
  flags: { key: string; label: string; vm653?: string }[];
}

type CommissionSafe = Omit<LotItem, "risk_score" | "risk_level" | "top_reason">;

export interface CommissionLot extends CommissionSafe {
  ss: SsIndicator;
}

export interface CommissionReport extends CommissionSafe {
  ss: SsIndicator;
  /** Route A (supplier–supplier) check steps only. */
  checks: string[];
  /** Neutral fact only: how often winner and runner-up bid together before. */
  pair: { available: boolean; count: number };
  protocol: LotDetail["protocol"];
  recommendation: { case: string; text: string; notes: string[]; primary_action: "refer" | "explain" | null };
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

export interface EdaSummary {
  volumes: { etender_deals: number; etender_total_on_site: number; icppa_lots: number; protocols: number; protocol_bids: number; [k: string]: number | string };
  participants_distribution: { n: number | string; lots: number; share: number }[];
  competition_curve: { n: number | string; lots: number; median_drop: number; share_drop_lt_1pct: number }[];
  monthly_deals: { month: string; lots: number }[];
  icppa_by_type: { type: string; lots: number; median_drop: number; has_contract: number }[];
  icppa_by_region: { region: string; lots: number }[];
  protocol_groups: {
    groups: Record<string, number>;
    flags: { flag: string; random: number; suspicious: number; control: number }[];
    qualified_bids?: Record<string, Record<string, number>>;
  };
  protocol_profiles: Record<string, number>;
  external: {
    imhof: { country: string; rows: number; cartel_share: number }[];
    imhof_screens: { screen: string; non_cartel: number; cartel: number }[];
    gti: { rows: number; countries: number; cartel_cases: number; cartel_share: number };
  };
  benchmark: { title: string; rows: { model: string; pr_auc: number; roc_auc: number; precision: number; recall: number; f1: number; fpr: number; p_at_10: number }[] }[];
}

export type EdaProfiles = Record<string, unknown>;

export interface RegionsResp {
  regions: Record<string, { name: string; total: number; red: number; red_share: number; amount: number }>;
  unmapped: { name: string; total: number; red: number };
  coverage: number;
  unmatched_region_names: string[];
}

export interface DistrictsResp {
  code: string;
  name: string;
  districts: { district: string; key: string; lat: number; lng: number; lots: number }[];
  unmatched: { district: string; lots: number }[];
}

export interface PairHistory {
  available: boolean;
  count: number;
  a_wins?: number;
  b_wins?: number;
  b_reserve?: number;
  items?: { trade_id: number; date: string | null; won: "a" | "b" | "other" }[];
  as_of?: string | null;
}

export interface GroupSummary {
  id: string;
  members: number;
  lots: number;
  handoffs: number;
  value: number;
  reciprocal: number;
  loops: number;
  top: string[];
}

export interface GroupDetail {
  id: string;
  nodes: { id: string; name: string; stir: string | null; refused: number; taken: number; masked: boolean }[];
  edges: { source: string; target: string; weight: number; reciprocal: boolean }[];
  lots: {
    trade_id: number;
    lot_number: string;
    refuser: string;
    refuser_name: string;
    taker: string;
    taker_name: string;
    refused_at: string | null;
    taken_at: string | null;
    value: number | null;
  }[];
  stats: { members: number; lots: number; handoffs: number; value: number; reciprocal: number; loops: number };
  disclaimer: string;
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
  sp.set("lang", getLang());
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
  region?: string;
  sort?: string;
  order?: string;
  limit?: number;
  offset?: number;
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`/api${path}${path.includes("?") ? "&" : "?"}lang=${getLang()}`, {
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
    patch: { status?: string; assignee?: string | null; urgent?: boolean; comment?: string; reason?: string; clear_assignee?: boolean },
  ) => post<unknown>(`/review/${tradeId}`, { actor, ...patch }),
  komCustomers: (mask: boolean, s?: AbortSignal) =>
    get<{ customers: { customer_stir: string; customer_name: string; lots: number; ss_lots: number }[] }>("/komissiya/customers", {}, mask, s),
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
  /** Full report for the Committee (Committee views only). */
  pdfUrl: (tradeId: number | string, dealId: number | null, mask: boolean) =>
    buildUrl(`/report/${tradeId}.pdf`, { deal_id: dealId }, mask),
  /** Commission report: built from the commission-filtered data (no score, no customer–supplier reasons). */
  komPdfUrl: (tradeId: number | string, dealId: number | null, mask: boolean) =>
    buildUrl(`/komissiya/report/${tradeId}.pdf`, { deal_id: dealId }, mask),
  eda: (mask: boolean, s?: AbortSignal) => get<EdaSummary>("/eda", {}, mask, s),
  indicators: (s?: AbortSignal) => get<IndicatorsTable>("/model/indicators", {}, false, s),
  scenario: (s?: AbortSignal) => get<ScenarioData>("/scenario/integration", {}, false, s),
  status: (s?: AbortSignal) => get<ProjectStatus>("/status", {}, false, s),
  edaProfiles: (mask: boolean, s?: AbortSignal) => get<EdaProfiles>("/eda/profiles", {}, mask, s),
  groups: (mask: boolean, s?: AbortSignal) =>
    get<{ groups: GroupSummary[]; total: number; lots: number; value: number; disclaimer: string }>("/groups", { limit: 200 }, mask, s),
  group: (id: string, mask: boolean, s?: AbortSignal) => get<GroupDetail>(`/groups/${encodeURIComponent(id)}`, {}, mask, s),
  groupOfFirm: (firm: string, s?: AbortSignal) =>
    get<{ group_id: string | null }>(`/groups/by-firm/${encodeURIComponent(firm)}`, {}, false, s),
  regions: (s?: AbortSignal) => get<RegionsResp>("/regions", {}, false, s),
  districts: (code: string, s?: AbortSignal) => get<DistrictsResp>(`/regions/${encodeURIComponent(code)}/districts`, {}, false, s),
  totals: (s?: AbortSignal) => get<{ lots_total: number; red_total: number; protocols_total: number; source: string }>("/totals", {}, false, s),
};
