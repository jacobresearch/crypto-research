// Circle business analysis, as of 2 January 2027. No valuation or buy/sell view.
import type { StockAnalysis } from "./types";

export const CRCL: StockAnalysis = {
  ticker: "CRCL",
  name: "Circle",
  asOf: "2 January 2027",
  summary:
    "Circle issues USDC, the largest regulated stablecoin, and earns mostly the interest on the reserves behind it, then pays a large share to distributors such as Coinbase. Its Q3 2026 revenue of $865m was flattered by a one-off token presale for its Arc blockchain; without it, revenue fell as interest rates dropped. The business depends on two things it does not control, rates and distribution, and its plan is to earn more from payments, its own chain and services.",
  stats: [
    { label: "Revenue and reserve income, Q3 2026", value: "$865M", note: "$683M excluding Arc presale" },
    { label: "Average USDC in circulation", value: "$73.3B", note: "Q3 2026, +8%" },
    { label: "Reserve return rate", value: "3.5%", note: "−61bp year on year" },
    { label: "Net income, Q3 2026", value: "$226M", note: "+5%" },
  ],
  sections: [
    {
      id: "business",
      title: "Business model and revenue streams",
      paras: [
        "Circle holds cash and short-term Treasuries, mostly through a BlackRock-managed fund, against every USDC in issue and keeps the interest. In Q3 2026 reserve income was $658m, down 8%, as a 3.5% reserve return rate (down 61 basis points) outweighed 8% growth in average USDC.",
        "The big cost is distribution: Circle pays partners, above all Coinbase, a share of reserve income for holding and promoting USDC. Revenue less distribution costs was $453m in Q3. Other revenue jumped to $207m, but $182m of that was a one-off presale of tokens for Arc, its new blockchain; excluding it, other revenue was about $25m and fell 14%.",
      ],
      table: {
        caption: "Q3 2026, reported and excluding the Arc token presale (US$ millions)",
        head: ["Line", "Reported", "Ex-presale", "Q3 2025"],
        rows: [
          ["Total revenue and reserve income", "865", "683", "740"],
          ["Reserve income", "658", "658", "711"],
          ["Other revenue", "207", "25", "29"],
          ["Revenue less distribution costs", "453", "271", "292"],
          ["Adjusted EBITDA", "317", "135", "171"],
        ],
        note: "Circle Q3 2026 results; ex-presale split from CoinDesk's calculation.",
      },
    },
    {
      id: "moat",
      title: "Competitive advantages and the moat",
      paras: [
        "USDC's advantage is regulation and trust: it is the stablecoin institutions, payment firms and regulators are most comfortable with, and it is compliant with the US GENIUS Act framework. It leads in payment uses; Visa settles in USDC among others.",
        "The weakness is that distribution is rented. Coinbase, exchanges and fintechs decide which dollar their users hold, and Circle pays them for it. Tether remains about two and a half times larger by supply, and banks, PayPal, Ripple and branded stablecoins all compete for the same role.",
      ],
    },
    {
      id: "tam",
      title: "Addressable market, penetration and runway",
      paras: [
        "USDC was about 25% of a stablecoin market worth about $277bn at the end of 2026, a market that shrank about 7% over the year. Public forecasts for 2030 range from about $2 trillion (Standard Chartered, BCG) to Citi's $4 trillion bull case; Circle has guided to 40% a year USDC growth over several years. Those are forecasts, not commitments, and they assume regulation keeps favouring regulated issuers.",
      ],
    },
    {
      id: "expansion",
      title: "Where it can realistically expand",
      bullets: [
        "Payments: the Circle Payments Network reached $41.3bn of annualised volume in Q3, and Circle agreed to buy Tazapay for B2B cross-border payments.",
        "Arc, its own blockchain, launched in September 2026; it could earn network fees and reduce dependence on other chains, but it is new.",
        "EURC and other currencies, where regulated issuers have an edge under MiCA.",
        "Tokenized funds (USYC) used as collateral on exchanges.",
      ],
    },
    {
      id: "swot",
      title: "SWOT",
      swot: {
        strengths: ["Most trusted regulated stablecoin", "Leader in payment volume", "Net profitable with a growing balance of USDC held on its own platform ($13.9B)"],
        weaknesses: ["Revenue tied to interest rates", "Large share of income paid to distributors", "Newer businesses still small without one-offs"],
        opportunities: ["Payments and B2B cross-border", "Arc network fees", "Growth of regulated stablecoins under GENIUS and MiCA"],
        threats: ["Falling rates", "Tether and bank-issued stablecoins", "Distributors launching their own stablecoins"],
      },
    },
    {
      id: "management",
      title: "Management and execution",
      paras: [
        "Co-founder Jeremy Allaire has led Circle through a long regulatory path to a US listing. Execution on products (Arc, payments network, Tazapay) has been steady. Costs are rising to fund them, and the company announced a chief financial officer transition alongside Q3 results.",
      ],
    },
    {
      id: "quality",
      title: "Earnings quality and margins",
      paras: [
        "Headline Q3 growth overstates the core business: revenue less distribution costs fell about 7% and adjusted EBITDA about 21% once the presale is removed. The core margin depends on the reserve rate and on how much USDC sits on Circle's own platform, where it does not pay distributors; that share rose to about 18%.",
      ],
    },
    {
      id: "risks",
      title: "The biggest risks",
      bullets: [
        "Interest rates: each cut reduces reserve income directly.",
        "Distribution: renegotiation with Coinbase or loss of a large partner.",
        "Competition from Tether, banks and branded stablecoins.",
        "Regulatory changes on yield sharing or reserve rules.",
      ],
    },
    {
      id: "bear-thesis",
      title: "The strongest case against the business",
      paras: [
        "Circle is a money-market fund with a crypto wrapper and a costly distribution deal: when rates fall, income falls, and it cannot raise prices because the product is a dollar. Its growth bets (Arc, payments) are small and will take years to replace interest income. Fair, but the counterpoint is that regulated dollars on chain are a new market, and Circle is best placed to capture institutional and payment uses if it grows.",
      ],
    },
    {
      id: "scores",
      title: "Business scorecard",
      scores: [
        ["Business quality", 7, "Regulated leader; income depends on rates"],
        ["Economic moat", 6, "Trust and regulation; distribution is rented"],
        ["Management", 7, "Long-term execution"],
        ["Financial health", 8, "Profitable, no reliance on debt"],
        ["Growth potential", 7, "Payments and new networks"],
        ["Disruption resistance", 6, "Many issuers can copy a dollar token"],
      ],
    },
  ],
  sources: [
    { label: "Circle Reports Third Quarter 2026 Results (4 November 2026)", href: "https://finviz.com/news/415158/circle-reports-third-quarter-2026-results" },
    { label: "Circle Q3 2026 data, including ex-presale figures (CoinDesk)", href: "https://www.coindesk.com/earnings/crcl-q3-2026-data" },
    { label: "Circle posts 85% EBITDA surge and $226M net income (MoneyCheck)", href: "https://moneycheck.com/circle-crcl-posts-85-ebitda-surge-and-226m-net-income-in-third-quarter-2026/" },
    { label: "Circle Q4 2025 results (SEC exhibit)", href: "https://sec.gov/Archives/edgar/data/1876042/000187604226000032/final_circlereportsfourt.htm" },
    { label: "Stablecoin market cap and share (DefiLlama, 25 December 2026)", href: "https://defillama.com/stablecoins?date=20261225" },
  ],
};
