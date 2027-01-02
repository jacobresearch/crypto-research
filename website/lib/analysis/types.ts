// Shape of a company business analysis page. No valuation, price targets or buy/sell views (app/companies/[ticker]/analysis).

export type AnalysisTable = { caption: string; head: string[]; rows: string[][]; note?: string };

export type AnalysisSection = {
  id: string;
  title: string;
  paras?: string[];
  bullets?: string[];
  table?: AnalysisTable;
  swot?: { strengths: string[]; weaknesses: string[]; opportunities: string[]; threats: string[] };
  /** [category, score out of 10, one-line reason] */
  scores?: [string, number, string][];
};

export type StockAnalysis = {
  ticker: string;
  name: string;
  asOf: string;
  /** The business in a few sentences: what it is, what drives it, what could go wrong. */
  summary: string;
  stats: { label: string; value: string; note?: string }[];
  sections: AnalysisSection[];
  sources: { label: string; href: string }[];
};
