// Shapes of the Biotech dashboard's signals (market-terminal/app/ingestion).

export type NihFundingData = {
  as_of: string;
  yearly: Record<string, { obligations_bn: number; complete: boolean }>;
  monthly: Record<string, number>;
  latest_full_year: string | null;
  current_fy: string;
  current_fy_months: number;
  current_fy_to_date_bn: number | null;
  previous_fy_same_months_bn: number | null;
  source: string;
};

export type DrugApprovalsData = {
  as_of: string;
  approvals: Record<string, { total: number; nda: number | null; bla: number | null; complete: boolean; through?: string }>;
  latest_full_year: string | null;
  source: string;
};

export type PharmaRdData = {
  as_of: string;
  group_members: string[];
  group_rd_bn: Record<string, number>;
  latest_year: string | null;
  source: string;
};

export type Trial = {
  nct: string;
  title: string;
  status: string | null;
  start: string | null;
  phase: number;
  sponsor: string | null;
  conditions?: string[];
};
export type TrialEvent = { date: string; company: string; nct: string; change: string; from?: string; to?: string };
export type AiTrialsData = {
  as_of: string;
  companies: Record<string, { trials: Trial[]; count: number; active: number; stopped: number; completed: number; highest_phase: string | null }>;
  totals: { trials: number; active: number; phase2_or_later: number; phase3: number; stopped: number };
  events: TrialEvent[];
  events_since: string;
  source: string;
};

export type PatentCliffData = {
  as_of: string;
  years: Record<string, { count: number; drugs: { ingredient: string; brands: string[]; company: string; ends: string; basis: string }[] }>;
  source: string;
};

export type PharmaSheetsData = {
  as_of: string;
  companies: {
    ticker: string;
    name: string;
    as_of: string;
    cash_includes_restricted?: boolean;
    cash_and_investments_bn: number | null;
    debt_bn: number | null;
    net_cash_bn: number | null;
  }[];
  total_cash_and_investments_bn: number;
  source: string;
};

export type DesciData = {
  as_of: string;
  tokens: {
    id: string;
    symbol: string;
    name: string | null;
    market_cap_usd: number | null;
    fdv_usd: number | null;
    volume_24h_usd: number | null;
    change_1y_pct: number | null;
    bio?: boolean;
    does?: string | null;
    turnover?: number | null;
  }[];
  total_market_cap_usd: number;
  bio_market_cap_usd?: number;
  bio_tokens?: number;
  small_cap_share_of_tokens: number | null;
  median_turnover: number | null;
  source: string;
};
