// Shape of a long-term stock analysis page (app/companies/[ticker]/analysis).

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
  price: string;
  verdict: { rating: string; summary: string; entry: string; sizing: string };
  stats: { label: string; value: string; note?: string }[];
  sections: AnalysisSection[];
  sources: { label: string; href: string }[];
};
