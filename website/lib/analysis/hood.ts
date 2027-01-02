// Robinhood business analysis, as of 2 January 2027. No valuation or buy/sell view.
// Figures come from Robinhood's Q3 2026 results and the public sources listed in `sources`.

import type { StockAnalysis } from "./types";

export const HOOD: StockAnalysis = {
  ticker: "HOOD",
  name: "Robinhood",
  asOf: "2 January 2027",
  summary:
    "A retail brokerage that has become a multi-product financial app: options, equities, crypto, prediction markets, a subscription, a credit card, banking and retirement accounts, now sold in the US, Europe, the UK and Canada. Revenue keeps growing (up 19% in the first nine months of 2026) because customers trade more products and bring more money, not because customer numbers are rising fast. Its fastest-growing line, prediction markets, is also its biggest regulatory risk, and its tokenization push (Stock Tokens on its own Robinhood Chain) is large in ambition but small in assets so far.",
  stats: [
    { label: "Revenue, Q3 2026", value: "$1.42B", note: "+12% year on year" },
    { label: "Funded customers", value: "28.7M", note: "+7% year on year" },
    { label: "Total platform assets", value: "$396B", note: "30 September 2026" },
    { label: "Adjusted EBITDA margin", value: "57%", note: "Q3 2026" },
  ],
  sections: [
    {
      id: "business",
      title: "Business model and revenue streams",
      paras: [
        "Robinhood earns money three ways. Transaction revenue comes mostly from payment for order flow on options and equities, spreads on crypto, and fees on event contracts (prediction markets). Net interest comes from customers' cash, margin loans and securities lending. Other revenue is mainly the Robinhood Gold subscription and, since 2026, fees for administering government-seeded Trump Accounts for children.",
        "The mix is shifting away from crypto. In Q3 2026 options brought in $399M (+31%), event contracts $173M (more than six times a year earlier) and equities $121M (+41%), while crypto fell 55% to $120M as crypto volumes dropped. Net interest fell 9% to $415M as rates and the cash sweep balance moved against it. Robinhood says 14 business lines now earn $100M or more a year.",
      ],
      table: {
        caption: "Revenue by line, Q3 2026 (US$ millions)",
        head: ["Line", "Q3 2026", "Change"],
        rows: [
          ["Options", "399", "+31%"],
          ["Event contracts", "173", "more than 6x"],
          ["Equities", "121", "+41%"],
          ["Crypto", "120", "−55%"],
          ["Other transaction revenue", "54", ""],
          ["Net interest", "415", "−9%"],
          ["Other (Gold, Trump Accounts)", "142", "+61%"],
          ["Total", "1,424", "+12%"],
        ],
        note: "Robinhood Q3 2026 results. Other transaction revenue is the remainder of $867M transaction-based revenue.",
      },
    },
    {
      id: "moat",
      title: "Competitive advantages and the moat",
      paras: [
        "The advantage is distribution and product speed, not technology that rivals cannot copy. Robinhood owns the relationship with 28.7 million funded customers, most of them younger investors, and ships new products into that base quickly: 17 were announced at its September event alone, from AI trading agents to 24/7 trading of selected US stocks and perpetual futures for eligible US customers.",
        "Switching costs are rising as customers hold more of their financial life there. Gold has 5.2 million subscribers (+34%), about 40% of new customers take it, and the Gold Card, banking (nearly $5B of deposits), retirement accounts ($36.6B) and managed portfolios give reasons to stay that a trading app alone did not.",
        "The moat is moderate. Commission-free trading is now standard, payment for order flow could be restricted, and large brokers (Schwab, Fidelity, Interactive Brokers) and crypto exchanges (Coinbase) compete for the same customers and products, including prediction markets.",
      ],
    },
    {
      id: "tokenization",
      title: "Tokenization: Stock Tokens and Robinhood Chain",
      paras: [
        "Robinhood is the most aggressive US broker in tokenized equities, but outside the US. In Europe it has sold Classic Stock Tokens, derivative contracts on US stocks, since June 2025. In July 2026 it launched transferable Stock Tokens, debt securities issued by Robinhood Assets (Jersey) and backed by the underlying shares, on its own Arbitrum-based network, Robinhood Chain.",
        "Activity is high relative to assets. Robinhood put cumulative Stock Token trading at about $15B with roughly 200,000 holders 100 days after launch, and its chain handled over $80B of decentralised-exchange volume in its first quarter. But the market value of the Jersey-issued tokens was around $119M in October, far behind Binance's bStocks and Ondo. The chain matters more than the tokens for now: it gives Robinhood a fee-earning network and a way to offer 24/7 trading to customers it cannot yet serve with tokens in the US.",
      ],
    },
    {
      id: "tam",
      title: "Addressable market, penetration and runway",
      paras: [
        "Robinhood's own measure of share is platform assets: $396B against tens of trillions held at US brokers and banks, so the runway is in winning a bigger share of existing customers' money rather than finding new customers. Net deposits of $71B over 12 months, a 21% growth rate on assets, show that is happening.",
        "Customer growth is slower, about 7% a year, and average revenue per user rose only 5% to $200. Growth therefore depends on each customer doing more, on international markets (Europe, the UK, Canada via WonderFi, and a Dubai licence with launch planned for 2027) and on new products, above all prediction markets and retirement.",
      ],
    },
    {
      id: "expansion",
      title: "Where it can realistically expand",
      bullets: [
        "Prediction markets: already a nine-figure quarterly line and growing fastest, through its own exchange venture Rothera (with Susquehanna) as well as Kalshi and other partners. The ceiling is set by regulators, not demand.",
        "Retirement and wealth: retirement assets up 51% to $36.6B, managed portfolios (Strategies) at $2B and trust accounts. Slower, stickier money that smooths trading cycles.",
        "Banking and cards: banking deposits and the Gold Card (1.3 million customers, over $19B of annualised payment volume) push it toward a primary financial account.",
        "International: crypto in the UK, brokerage and tokens in Europe, Canada through WonderFi and Dubai from 2027. Each market needs its own licence, so progress is steady rather than fast.",
        "Tokenized equities and Robinhood Chain: the longer-term bet. Realistic outside the US now; inside the US it depends on SEC rules for tokenized securities.",
      ],
    },
    {
      id: "swot",
      title: "SWOT",
      swot: {
        strengths: [
          "28.7M funded customers and fast product shipping",
          "Diversified revenue: options, equities, event contracts, interest and subscriptions",
          "Adjusted EBITDA margin of 57%",
          "Owns a blockchain, an exchange venture and Bitstamp for crypto",
        ],
        weaknesses: [
          "Still highly sensitive to trading activity and market mood",
          "Slow customer growth and modest ARPU growth",
          "Payment for order flow remains central to revenue",
          "Net income fell 14% in Q3 as costs and credit-loss provisions rose",
        ],
        opportunities: [
          "Prediction markets as a large new revenue line",
          "Retirement, banking and Trump Accounts bringing long-term assets",
          "International expansion and tokenized stocks outside the US",
          "24/7 trading and AI agents for active traders",
        ],
        threats: [
          "State action against sports event contracts, including cease-and-desist orders",
          "Possible rules against payment for order flow",
          "Competition from large brokers and crypto exchanges in every product",
          "A long crypto downturn: crypto volumes fell 38% year on year in Q3",
        ],
      },
    },
    {
      id: "management",
      title: "Management, execution and insider ownership",
      paras: [
        "Execution has been strong since 2024: a steady flow of products, acquisitions (Bitstamp, WonderFi) and new lines that each reach meaningful revenue. Cost control slipped in 2026: adjusted operating expenses and share-based pay are guided to $2.675B to $2.75B for the year, and total operating expenses rose 16% in Q3, including $71M of credit-loss provisions as margin lending and cards grow.",
        "Control sits with the founders. Robinhood has two share classes; 108 million Class B shares, held mainly by the founders, carry extra votes, so outside shareholders have limited influence. The company's culture of moving into contested areas first (prediction markets, tokens, Trump Accounts) has driven growth and regulatory friction in equal measure.",
      ],
    },
    {
      id: "balance-sheet",
      title: "Balance sheet, cash, debt, SBC and dilution",
      paras: [
        "Robinhood held $5.8B of cash and cash equivalents at the end of September, against long-term borrowings of $2.66B and equity of $10.1B. Total assets grew to $58.3B from $38.1B at the start of the year, mostly customer-related balances as the margin book rose 59% to $22.1B.",
        "In June 2026 it issued $2.2B of 0% convertible notes due 2029, convertible at about $174 a share, with capped calls that it says offset dilution up to about $238 a share. Buybacks have been modest: $1.3B since Q3 2024 for 27 million shares, and only $25M in Q3 2026.",
      ],
      table: {
        caption: "Financial position, 30 September 2026 (US$ billions)",
        head: ["Item", "Amount"],
        rows: [
          ["Cash and cash equivalents", "5.8"],
          ["Long-term borrowings", "2.66"],
          ["of which 0% convertible notes due 2029 (issued June 2026)", "2.2"],
          ["Total assets", "58.3"],
          ["Stockholders' equity", "10.1"],
          ["Margin book", "22.1"],
        ],
        note: "Robinhood Q3 2026 results; convertible notes from the June 2026 offering announcements. The convertible is assumed to sit within long-term borrowings.",
      },
    },
    {
      id: "quality",
      title: "Earnings quality, operating leverage and margins",
      paras: [
        "Margins are high but have come down. Adjusted EBITDA was $808M, a 57% margin, up 9% in dollars; GAAP net income fell 14% to $476M, including $67M of unrealised losses on its venture fund, RVI. Adjusted net income fell 3% to $550M.",
        "Operating leverage is weaker than in 2025 because Robinhood is spending on new lines, international expansion and credit. The quality question is mix: event-contract and options revenue depend on trading activity, and interest revenue on rates and balances, so earnings swing with markets more than a wealth manager's would.",
      ],
    },
    {
      id: "customers",
      title: "Customers, predictability and unit economics",
      paras: [
        "No single customer matters, which is a strength. Predictability is low: trading volumes, crypto prices and interest rates drive most revenue, and the quarter-to-quarter swing in crypto (down 55%) shows how fast a line can shrink. Subscriptions, interest on stable balances and retirement assets are the steadier parts.",
        "Unit economics are improving slowly: ARPU of $200 (+5%), Gold adoption rising, and net deposits of $15.7B in the quarter, an annualised 17% of platform assets. October deposits passed $13B, though $6B of that was the Dell family's contribution to Trump Accounts, much of which customers had not yet claimed.",
      ],
    },
    {
      id: "risks",
      title: "The biggest risks",
      bullets: [
        "Regulatory: state cease-and-desist orders and lawsuits over sports event contracts; a CFTC rule in December classifying sporting events as gaming; possible limits on payment for order flow.",
        "Market: trading, crypto and margin lending all fall in a downturn; crypto volumes were already down 38% in Q3.",
        "Credit: a growing margin book and credit card bring loss provisions that did not exist a few years ago.",
        "Competitive: Interactive Brokers, Coinbase and large brokers offer the same products, including prediction markets and tokenized stocks.",
        "Execution: many new products and countries at once stretch management and compliance.",
      ],
    },
    {
      id: "bear-thesis",
      title: "The strongest case against the business",
      paras: [
        "The steelman: Robinhood is still a trading app whose revenue rises and falls with speculation. Each cycle has a new driver, meme stocks, then crypto, now prediction markets, and each draws regulators. If states win on sports contracts and payment for order flow is restricted, two of its largest revenue sources shrink at once, while slow customer growth leaves little to offset it.",
        "Legitimate: dependence on trading activity and regulatory exposure are real, and the Q3 fall in net income shows costs rising faster than revenue. Exaggerated: the revenue base is broader than in any previous cycle, with subscriptions, banking, retirement and Trump Account fees growing, and net deposits of $71B a year show customers moving savings there, not just trading money.",
      ],
    },
    {
      id: "blind-spots",
      title: "What the optimistic view could be missing",
      bullets: [
        "Trump Account enrolments and the Dell contribution inflate customer and deposit figures with money many families have not claimed or chosen.",
        "Stock Token activity is driven by crypto-native traders and fee subsidies; Robinhood was covering swap fees above 50 cents until year end.",
        "Rothera is a joint venture Robinhood does not fully own or control, so not all of its revenue is Robinhood's.",
      ],
    },
    {
      id: "scores",
      title: "Business scorecard",
      scores: [
        ["Business quality", 7, "Broad product set, high margins, cyclical revenue"],
        ["Economic moat", 6, "Distribution and brand; products are copyable"],
        ["Management", 7, "Fast execution; founder control and regulatory friction"],
        ["Capital allocation", 6, "Sensible acquisitions; convertible issued, modest buybacks"],
        ["Financial health", 8, "Net cash at the holding level; growing credit exposure"],
        ["Growth potential", 7, "Prediction markets, retirement, international"],
        ["Profitability potential", 7, "57% adjusted EBITDA margin, under cost pressure"],
        ["Disruption resistance", 6, "Regulation is the bigger threat than rivals"],
      ],
    },
  ],
  sources: [
    { label: "Robinhood Reports Third Quarter 2026 Results (27 October 2026)", href: "https://finviz.com/news/409270/robinhood-reports-third-quarter-2026-results" },
    { label: "Robinhood closes $2.2B of 0.00% convertible notes due 2029 (25 June 2026)", href: "https://investors.robinhood.com/news-releases/news-release-details/robinhood-closes-offering-22-billion-000-convertible-senior" },
    { label: "Robinhood prices $2.0B convertible notes offering (22 June 2026)", href: "https://investors.robinhood.com/news-releases/news-release-details/robinhood-announces-pricing-private-offering-20-billion" },
    { label: "Robinhood Chain mainnet and Stock Tokens launch (1 July 2026)", href: "https://robinhood.com/us/en/newsroom/robinhood-accelerates-global-expansion-robinhood-chain-mainnet-stock-tokens-agentic-trading/" },
    { label: "Stock Tokens: tokenized debt securities issued by Robinhood Assets (Jersey)", href: "https://robinhood.com/rhj/stocktokens/" },
    { label: "Robinhood puts Stock Token trading at $15B (Finance Magnates, 13 October 2026)", href: "https://www.financemagnates.com/fintech/robinhood-puts-stock-token-trading-at-15-billion-as-its-blockchain-turns-100-days/" },
    { label: "Robinhood's event contracts in November and state action (Finance Magnates)", href: "https://financemagnates.com/forex/robinhoods-event-contracts-hit-65-billion-in-november-while-crypto-volume-takes-a-seat" },
    { label: "Robinhood, Crypto.com and OG.com prediction markets (8 September 2026)", href: "https://robinhood.com/us/en/newsroom/robinhood-cryptocom" },
  ],
};
