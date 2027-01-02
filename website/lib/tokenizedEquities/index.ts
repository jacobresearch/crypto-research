import raw from "./data.json";

export type Dated = { date: string; src?: string[] };
export type Product = { name: string; status: string; what: string };
export type Licence = { name: string; src: string[] };
export type Deal = Dated & { kind: string; text: string };
export type Adoption = Dated & { metric: string; value: string };
export type Update = { date: string; text: string; publisher: string; url: string };
export type Source = { url: string; publisher: string; date: string; title: string };

export type Company = {
  num: string;
  slug: string;
  name: string;
  /** Listed companies only. */
  ticker?: string;
  group: string;
  hq: string;
  layers: string[];
  models: string[];
  summary: string;
  aim: string;
  products: Product[];
  licenses: Licence[];
  deals: Deal[];
  adoption: Adoption[];
  swot: { s: string[]; w: string[]; o: string[]; t: string[] };
  sources: string[];
  updates: Update[];
};

const data = raw as { as_of: string; companies: Company[]; sources: Record<string, Source> };

export const AS_OF = data.as_of;
export const companies = data.companies;
export const sources = data.sources;

export const bySlug = (slug: string) => companies.find((c) => c.slug === slug);

export const GROUPS = [
  "Exchanges and brokers",
  "Issuers and servicers",
  "Market infrastructure",
  "Brokerage and custody",
  "Regional platforms",
  "Networks and DeFi",
];

// The value chain, from the company whose shares are tokenized to the
// investor who uses them. A company can sit in several layers.
export const LAYERS: { name: string; what: string }[] = [
  { name: "Shareholder record", what: "Keeps the official register of who owns the shares" },
  { name: "Token issuance", what: "Creates the token and the legal wrapper around it" },
  { name: "Brokerage and liquidity", what: "Buys and holds the real shares, mints and redeems tokens, makes markets" },
  { name: "Custody and settlement", what: "Safekeeps tokens and shares; moves cash and securities" },
  { name: "Venue", what: "Matches buyers and sellers, on or off chain" },
  { name: "Distribution and trading", what: "Puts tokens in front of investors in apps and exchanges" },
  { name: "Financing", what: "Lends against tokens or uses them as collateral" },
  { name: "Networks", what: "Blockchains, data and messaging the rest runs on" },
];

// What the holder actually owns, in plain words. Based on the SEC staff's
// January 2026 distinction between issuer-sponsored and third-party tokens.
export const MODELS: { name: string; owns: string }[] = [
  { name: "Issuer-sponsored share", owns: "A real share recorded on the company's own register, in token form" },
  { name: "Custodial entitlement", owns: "A legal entitlement to a real share held by an intermediary" },
  { name: "Third-party backed claim", owns: "A certificate or debt claim on an issuer that holds the shares; no shareholder rights" },
  { name: "Secondary blockchain record", owns: "A real brokerage position, with the token as a copy of the record" },
  { name: "Synthetic exposure", owns: "A derivative that tracks the price; no share behind it" },
  { name: "Tokenized fund", owns: "Units in a fund that holds the stocks" },
  { name: "Brokerage access", owns: "Ordinary shares in a brokerage account, sold alongside tokens" },
  { name: "Infrastructure", owns: "Not an investor product: technology, custody, cash or data" },
];

// Market-wide figures, each from a dated public source.
export const MARKET: { label: string; value: string; note: string; url: string; publisher: string }[] = [
  {
    label: "Tokenized stock value",
    value: "$3.53bn",
    note: "13 Dec 2026, up from $586m on 1 Jan (CoinGecko)",
    url: "https://ambcrypto.com/tokenized-stocks-surge-501-as-sec-rethinks-u-s-trading-rules-details/",
    publisher: "AMBCrypto",
  },
  {
    label: "Tokenized stock holders",
    value: "5.17m",
    note: "15 Dec 2026, all networks",
    url: "https://www.theblock.co/newsletters/tokenization-briefing/2026-12-17-bitcoin-fell-32-tokenized-assets-grew-65-455688",
    publisher: "The Block",
  },
  {
    label: "Share held by bStocks and Ondo",
    value: "About 60%",
    note: "Of tokenized stock value, December 2026",
    url: "https://www.theblock.co/newsletters/tokenization-briefing/2026-12-17-bitcoin-fell-32-tokenized-assets-grew-65-455688",
    publisher: "The Block",
  },
  {
    label: "Shares held by Alpaca behind tokens",
    value: "Over $4.4bn",
    note: "December 2026, about eight times a year earlier",
    url: "https://fortune.com/2026/12/21/tokenized-stocks-alpaca-yoshi-yokokawa-scaling-payward-xpo-nyse-global-markets/",
    publisher: "Fortune",
  },
];

export const RULES: { date: string; text: string; url: string; publisher: string }[] = [
  {
    date: "2026-09-17",
    text: "SEC innovation exemption: temporary, conditional relief for tokenized-securities venues, to 2031. OKXICE launched under it.",
    url: "https://www.sec.gov/about/crypto-task-force/cryptosec",
    publisher: "SEC",
  },
  {
    date: "2026-12-15",
    text: "SEC staff no-action letter lets WisdomTree issue one class of ETF shares in both ordinary and token form.",
    url: "https://theblock.co/news/regulation/2026-12-15-sec-no-action-letter-opens-door-wisdomtrees-tokenized-500-company-etf-455657",
    publisher: "The Block",
  },
  {
    date: "2026-12-18",
    text: "SEC staff no-action letter on Equiniti's securities tokenization programme, ahead of Bullish closing the acquisition.",
    url: "https://coinpaper.com/40797/tokenized-stocks-in-2027-are-traditional-stock-markets-about-to-change",
    publisher: "Coinpaper",
  },
];

export const monthLabel = (d: string) => {
  const m = d.match(/^(\d{4})-(\d{2})(?:-(\d{2}))?$/);
  if (!m) return d.replace(/^(\d{4})-(Q\d|H\d)$/, "$2 $1");
  const month = new Date(`${m[1]}-${m[2]}-01T00:00:00Z`).toLocaleString("en-GB", { month: "short", timeZone: "UTC" });
  return m[3] ? `${Number(m[3])} ${month} ${m[1]}` : `${month} ${m[1]}`;
};

// Names used elsewhere on the site (landscapes, company lists) for companies
// that have a tokenized-equities profile.
const ALIASES: Record<string, string> = {
  "Ondo Finance": "ondo",
  "Ondo Global Markets": "ondo",
  Superstate: "superstate",
  Securitize: "securitize",
  "Tokeny (Apex Group)": "tokeny",
  Robinhood: "robinhood",
  "Kraken xStocks": "kraken-xstocks",
  Dinari: "dinari",
  "Figure Technology": "figure",
  "JPMorgan Kinexys": "jpmorgan-kinexys",
  "Broadridge DLR": "broadridge",
  Broadridge: "broadridge",
  DTCC: "dtcc",
  Euroclear: "euroclear",
  "Canton Network": "canton",
  Canton: "canton",
  "Digital Asset": "canton",
  Solana: "solana",
  tZERO: "tzero",
  "SIX Digital Exchange": "six-sdx",
  Nasdaq: "nasdaq",
  Chainlink: "chainlink",
  "Anchorage Digital": "anchorage",
  Fireblocks: "fireblocks",
  Coinbase: "coinbase",
  "Coinbase Custody": "coinbase",
};

/** The tokenized-equities profile for a company name, if there is one. */
export function tokenizedProfileHref(name: string): string | undefined {
  const slug = ALIASES[name] ?? companies.find((c) => c.name === name)?.slug;
  return slug ? `/dashboards/tokenization/tokenized-equities/${slug}` : undefined;
}

/** The tokenized-equities profile for a listed company, by ticker. */
export function tokenizedProfileForTicker(ticker: string): Company | undefined {
  return companies.find((c) => c.ticker?.toLowerCase() === ticker.toLowerCase());
}
