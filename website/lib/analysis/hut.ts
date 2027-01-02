// Hut 8 business analysis, as of 2 January 2027. No valuation or buy/sell view.
import type { StockAnalysis } from "./types";

export const HUT: StockAnalysis = {
  "ticker": "HUT",
  "name": "Hut 8",
  "asOf": "2 January 2027",
  "summary": "Hut 8 describes itself as a power-first infrastructure platform: it secures energy capacity and develops AI data-centre campuses, led by River Bend in Louisiana and Beacon Point, while its majority-owned American Bitcoin mines bitcoin. Q3 2026 revenue was $71m, mostly compute (mining), and 1,330 MW is under construction, with first data halls due from Q2 2027.",
  "stats": [
    {
      "label": "Revenue, Q3 2026",
      "value": "$71.1M",
      "note": "vs $83.5M a year earlier"
    },
    {
      "label": "Capacity under construction",
      "value": "1,330 MW",
      "note": "River Bend and Beacon Point"
    },
    {
      "label": "Capacity under exclusivity",
      "value": "3,180 MW",
      "note": "+1,300 MW in Q3"
    },
    {
      "label": "Net income, Q3 2026",
      "value": "$189.5M",
      "note": "Includes bitcoin gains"
    }
  ],
  "sections": [
    {
      "id": "business",
      "title": "Business model and revenue streams",
      "paras": [
        "In Q3 2026 revenue was $68.4m from Compute (largely American Bitcoin's mining), $1.4m from Digital Infrastructure and $1.3m from Power. Hut 8 sold its traditional cloud business, keeping the buyer as a colocation tenant. Its growth plan is AI campuses: the Beacon Point tenant doubled its contracted capacity with a Phase 2 lease, and River Bend's first data hall is due in Q2 2027."
      ]
    },
    {
      "id": "moat",
      "title": "Competitive advantages",
      "paras": [
        "Hut 8's advantage is originating power: it has 7,859 MW across sites in diligence, exclusivity, development and construction. It aims to fund campuses at the project level without parent equity or recourse debt. Like peers, it must still deliver buildings on time."
      ]
    },
    {
      "id": "swot",
      "title": "SWOT",
      "swot": {
        "strengths": [
          "Large power pipeline",
          "Project-level financing",
          "Strong liquidity"
        ],
        "weaknesses": [
          "Revenue still from mining",
          "Earnings swing with bitcoin"
        ],
        "opportunities": [
          "River Bend and Beacon Point leases",
          "New regions under exclusivity"
        ],
        "threats": [
          "Construction delays",
          "Tenant concentration",
          "Bitcoin price falls"
        ]
      }
    },
    {
      "id": "balance-sheet",
      "title": "Balance sheet and funding",
      "paras": [
        "Hut 8 reported about $6.6bn of unrestricted and restricted cash and short-term investments, much of it tied to projects, plus $697m of bitcoin attributable to the company. It closed a $1.07bn secured revolving credit facility and bought back $250m of shares, funded by bitcoin sales."
      ]
    },
    {
      "id": "risks",
      "title": "The biggest risks",
      "bullets": [
        "Delivering River Bend and Beacon Point on time.",
        "Reliance on a few AI tenants.",
        "Mining results tied to bitcoin.",
        "Complex structure with American Bitcoin."
      ]
    },
    {
      "id": "bear-thesis",
      "title": "The strongest case against the business",
      "paras": [
        "Today's revenue is mostly bitcoin mining, which is shrinking, while the AI campuses will not pay rent until 2027 and later. The counterpoint is its large financed pipeline and the buybacks funded without issuing shares."
      ]
    },
    {
      "id": "scores",
      "title": "Business scorecard",
      "scores": [
        [
          "Business quality",
          6,
          "Transitioning"
        ],
        [
          "Economic moat",
          6,
          "Power origination"
        ],
        [
          "Management",
          7,
          "Disciplined funding"
        ],
        [
          "Financial health",
          7,
          "Project-level funding, liquidity"
        ],
        [
          "Growth potential",
          8,
          "1,330 MW under construction"
        ],
        [
          "Disruption resistance",
          6,
          "Competition for tenants"
        ]
      ]
    }
  ],
  "sources": [
    {
      "label": "Hut 8 Reports Third Quarter 2026 Results",
      "href": "https://www.placera.se/pressmeddelanden/hut-8-mining-hut-8-reports-third-quarter-2026-results-20261104"
    },
    {
      "label": "Hut 8 Q3 2026 results, 8-K exhibit",
      "href": "https://last10k.com/sec-filings/hut/0001104659-26-122347.htm"
    },
    {
      "label": "Hut 8 Q3 2026 results (Investing News)",
      "href": "https://investingnews.com/hut-8-reports-third-quarter-2026-results/"
    }
  ]
};
