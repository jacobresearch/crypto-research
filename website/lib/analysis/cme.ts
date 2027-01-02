// CME Group business analysis, as of 2 January 2027. No valuation or buy/sell view.
import type { StockAnalysis } from "./types";

export const CME: StockAnalysis = {
  "ticker": "CME",
  "name": "CME Group",
  "asOf": "2 January 2027",
  "summary": "CME Group runs the world's largest derivatives exchange and clearing house, covering interest rates, equity indexes, energy, metals, agriculture, FX and crypto. Q3 2026 revenue was $1.74bn, up 13%, on record third-quarter volume of 29.4 million contracts a day. Its strength is benchmark contracts and clearing that traders can't easily move elsewhere.",
  "stats": [
    {
      "label": "Revenue, Q3 2026",
      "value": "$1.74B",
      "note": "+13% year on year"
    },
    {
      "label": "Average daily volume",
      "value": "29.4M",
      "note": "Record for a third quarter"
    },
    {
      "label": "Market data revenue",
      "value": "$243M",
      "note": "+20%, a record"
    },
    {
      "label": "Net income, Q3 2026",
      "value": "$1.0B",
      "note": "Adjusted $1.1B"
    }
  ],
  "sections": [
    {
      "id": "business",
      "title": "Business model and revenue streams",
      "paras": [
        "CME earns most revenue from clearing and transaction fees ($1.4bn in Q3 2026, at an average $0.679 per contract) and the rest from market data and its BrokerTec and EBS trading platforms. Volume grew by double digits across all six asset classes, and non-US volume reached a third-quarter high of 9 million contracts a day."
      ]
    },
    {
      "id": "moat",
      "title": "Competitive advantages",
      "paras": [
        "Liquidity attracts liquidity: its benchmark contracts (Treasury, SOFR, S&P 500, WTI, gold) and its clearing house, which nets positions to save margin, are hard to replicate. CME reported a record $100bn a day of capital efficiencies for clients. It is also moving to Google Cloud."
      ]
    },
    {
      "id": "swot",
      "title": "SWOT",
      "swot": {
        "strengths": [
          "Benchmark contracts and clearing",
          "High margins and strong cash flow"
        ],
        "weaknesses": [
          "Revenue rises and falls with volatility",
          "Fee pressure from large clients"
        ],
        "opportunities": [
          "Crypto and 24/7 trading",
          "International growth",
          "Market data"
        ],
        "threats": [
          "New competitors in futures",
          "Tokenized and 24/7 venues",
          "Regulation"
        ]
      }
    },
    {
      "id": "balance-sheet",
      "title": "Balance sheet and funding",
      "paras": [
        "At 30 September CME had $2.4bn of cash and $3.4bn of debt. In the quarter it returned almost $1bn to shareholders: $465m in dividends and $524m in buybacks."
      ]
    },
    {
      "id": "risks",
      "title": "The biggest risks",
      "bullets": [
        "Lower volatility reducing volume.",
        "Competition from new futures exchanges.",
        "Technology and cloud-migration risk.",
        "Changes to regulation or tax treatment of futures."
      ]
    },
    {
      "id": "bear-thesis",
      "title": "The strongest case against the business",
      "paras": [
        "CME's growth depends on market turbulence, and calmer markets reduce volumes. New venues, including crypto-native and 24/7 platforms, are trying to take share. The counterpoint is its record volumes and the stickiness of its clearing."
      ]
    },
    {
      "id": "scores",
      "title": "Business scorecard",
      "scores": [
        [
          "Business quality",
          9,
          "High-margin exchange"
        ],
        [
          "Economic moat",
          9,
          "Benchmarks and clearing"
        ],
        [
          "Management",
          8,
          "Steady execution"
        ],
        [
          "Financial health",
          9,
          "Strong cash flow"
        ],
        [
          "Growth potential",
          6,
          "Volume-driven"
        ],
        [
          "Disruption resistance",
          7,
          "New venues"
        ]
      ]
    }
  ],
  "sources": [
    {
      "label": "CME Group Q3 2026 results (SEC 8-K exhibit)",
      "href": "https://www.sec.gov/Archives/edgar/data/0001156375/000115637526000065/exhibit9919302026.htm"
    },
    {
      "label": "CME Group reports highest Q3 revenue on record",
      "href": "https://www.cmegroup.com/media-room/press-releases/2026/10/21/cme_group_inc_reportshighestq3revenueonrecordforq32026.html"
    },
    {
      "label": "CME Group Q3 2026 (Mondo Visione)",
      "href": "https://mondovisione.com/media-and-resources/news/cme-group-inc-reports-highest-q3-revenue-on-record-for-q3-2026-20261021/"
    },
    {
      "label": "CME Group Q3 2026 earnings (Earnings Whispers)",
      "href": "https://www.earningswhispers.com/epsdetails/CME/202609"
    }
  ]
};
