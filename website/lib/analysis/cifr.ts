// Cipher Digital business analysis, as of 2 January 2027. No valuation or buy/sell view.
import type { StockAnalysis } from "./types";

export const CIFR: StockAnalysis = {
  "ticker": "CIFR",
  "name": "Cipher Digital",
  "asOf": "2 January 2027",
  "summary": "Cipher Digital (formerly Cipher Mining) is turning from bitcoin mining into an AI data-centre landlord. It has three contracted campuses totalling 700 MW with about $16.6bn of base-term lease revenue, including leases with AWS and a Google-backed Fluidstack deal. Q3 2026 brought its first lease revenue, $5.9m of total revenue of $26.7m; most value depends on campuses still being built.",
  "stats": [
    {
      "label": "Revenue, Q3 2026",
      "value": "$26.7M",
      "note": "vs $71.7M a year earlier"
    },
    {
      "label": "First HPC lease revenue",
      "value": "$5.9M",
      "note": "Black Pearl"
    },
    {
      "label": "Contracted HPC revenue",
      "value": "$16.6B",
      "note": "700 MW, 17.3-year average term"
    },
    {
      "label": "Adjusted EBITDA, Q3",
      "value": "−$10.0M",
      "note": "Net income $31.6M from warrant gains"
    }
  ],
  "sections": [
    {
      "id": "business",
      "title": "Business model and revenue streams",
      "paras": [
        "Cipher builds data-centre campuses in Texas and leases them to AI tenants. Its leases include a 15-year, roughly $5.5bn AWS lease, a 10-year Fluidstack hosting deal backed by a $1.4bn Google guarantee, and a Barber Lake lease extended to 20 years with a leading AI lab, lifting that site's contracted revenue to about $9.1bn. Bitcoin mining revenue fell 71% to $20.8m in Q3 2026."
      ]
    },
    {
      "id": "moat",
      "title": "Competitive advantages",
      "paras": [
        "Its edge is power and sites in Texas plus long leases with strong counterparties. The company projects average annualised net operating income of $864m once its contracted campuses run. Newer sites depend on ERCOT grid processes, with Reveille targeted for Q3 2027, Ulysses for Q4 2027 and Colchis for 2028."
      ]
    },
    {
      "id": "swot",
      "title": "SWOT",
      "swot": {
        "strengths": [
          "Long leases with AWS, Google-backed Fluidstack and an AI lab",
          "Weighted lease term over 17 years"
        ],
        "weaknesses": [
          "Revenue small today",
          "Negative adjusted EBITDA"
        ],
        "opportunities": [
          "More campuses in Texas",
          "Lease extensions"
        ],
        "threats": [
          "Construction and grid delays",
          "Financing costs",
          "Tenant concentration"
        ]
      }
    },
    {
      "id": "balance-sheet",
      "title": "Balance sheet and funding",
      "paras": [
        "Cipher funds most of its construction itself, so it relies on debt and equity markets until rent ramps up. Q3 net income of $31.6m came from a $127.2m non-cash warrant gain; underlying operations lost money."
      ]
    },
    {
      "id": "risks",
      "title": "The biggest risks",
      "bullets": [
        "Delivery on schedule.",
        "Funding large capex before rent arrives.",
        "Dependence on a handful of tenants.",
        "Grid interconnection timing in Texas."
      ]
    },
    {
      "id": "bear-thesis",
      "title": "The strongest case against the business",
      "paras": [
        "Nearly all of Cipher's value is in future campuses, and current operations lose money while mining shrinks. Any delay pushes out rent while costs continue. The counterpoint is the length and quality of its contracts."
      ]
    },
    {
      "id": "scores",
      "title": "Business scorecard",
      "scores": [
        [
          "Business quality",
          6,
          "Contracted, early"
        ],
        [
          "Economic moat",
          6,
          "Texas power and long leases"
        ],
        [
          "Management",
          7,
          "Strong deal flow"
        ],
        [
          "Financial health",
          5,
          "Capex-heavy"
        ],
        [
          "Growth potential",
          8,
          "$16.6B contracted"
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
      "label": "Cipher Digital Q3 2026 earnings summary (Quartr)",
      "href": "https://quartr.com/events/cipher-digital-inc-cifr-q3-2026_ofjNv9nB"
    },
    {
      "label": "Cipher Digital reports $27 million in Q3 revenue as HPC leasing begins",
      "href": "https://finviz.com/news/413236/cipher-digital-reports-27-million-in-q3-revenue-as-hpc-leasing-begins-and-contracted-revenue-reaches-91-billion-at-barber-lake"
    },
    {
      "label": "Cipher Digital books first HPC lease revenue (Crypto Briefing)",
      "href": "https://cryptobriefing.com/cipher-digital-first-hpc-lease-revenue/"
    },
    {
      "label": "Cipher Mining third quarter 2025 business update (AWS lease)",
      "href": "https://finviz.com/news/214745/cipher-mining-provides-third-quarter-2025-business-update"
    }
  ]
};
