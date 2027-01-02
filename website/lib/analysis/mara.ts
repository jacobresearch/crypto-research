// MARA Holdings business analysis, as of 2 January 2027. No valuation or buy/sell view.
import type { StockAnalysis } from "./types";

export const MARA: StockAnalysis = {
  "ticker": "MARA",
  "name": "MARA Holdings",
  "asOf": "2 January 2027",
  "summary": "The largest US-listed bitcoin miner, now repositioning its 1.9 GW of energised capacity toward AI and other contracted computing. Q3 2026 revenue fell 35% to $164m as the price of bitcoin mined dropped 37%, while a $634m net profit came mostly from gains on the bitcoin it holds. After the quarter it sold 13,597 BTC and repaid its bitcoin-backed loans.",
  "stats": [
    {
      "label": "Revenue, Q3 2026",
      "value": "$164.2M",
      "note": "−35% year on year"
    },
    {
      "label": "Bitcoin held",
      "value": "34,012 BTC",
      "note": "30 September 2026, before later sales"
    },
    {
      "label": "Energised capacity",
      "value": "1.9 GW",
      "note": "19 data centres"
    },
    {
      "label": "Net income, Q3 2026",
      "value": "$634M",
      "note": "Mostly bitcoin fair-value gains"
    }
  ],
  "sections": [
    {
      "id": "business",
      "title": "Business model and revenue streams",
      "paras": [
        "MARA earns almost all its revenue from mining bitcoin. In Q3 2026 it produced 2,247 BTC (24.4 a day), but the average price of bitcoin mined fell to $71,688 from $114,440, cutting mining revenue 34% to $159m. It has ended third-party hosting and is developing AI and critical IT infrastructure, keeping mining as a flexible load on its power."
      ],
      "table": {
        "caption": "Quarterly revenue (US$ millions)",
        "head": [
          "Quarter",
          "Bitcoin mining",
          "Total"
        ],
        "rows": [
          [
            "Q1 2026",
            "172.2",
            "174.6"
          ],
          [
            "Q2 2026",
            "170.1",
            "174.9"
          ],
          [
            "Q3 2026",
            "159.0",
            "164.2"
          ]
        ],
        "note": "MARA 10-Q filings."
      }
    },
    {
      "id": "moat",
      "title": "Competitive advantages",
      "paras": [
        "Its advantage is scale in power: 1.9 GW energised, with a possible path to about 4.8 GW if the Long Ridge deal closes and Matagorda is energised. Owned power sites are what AI tenants want. Mining itself has little moat: revenue depends on bitcoin's price and the network's total hashrate."
      ]
    },
    {
      "id": "swot",
      "title": "SWOT",
      "swot": {
        "strengths": [
          "Large energised power base",
          "Big bitcoin and cash reserves ($3.78B combined at quarter-end)"
        ],
        "weaknesses": [
          "Mining revenue tied to bitcoin price",
          "No signed large AI lease yet"
        ],
        "opportunities": [
          "Convert power to AI and HPC leases",
          "Long Ridge and Matagorda expansion"
        ],
        "threats": [
          "Bitcoin price falls",
          "Rising network difficulty",
          "Competition for AI tenants"
        ]
      }
    },
    {
      "id": "balance-sheet",
      "title": "Balance sheet and funding",
      "paras": [
        "At 30 September MARA had $946.5m of cash and 34,012 BTC. After the quarter it sold 13,597 BTC for about $1.1bn and used $750m to repay all its bitcoin-collateralised loans, reducing risk but also its bitcoin exposure."
      ]
    },
    {
      "id": "risks",
      "title": "The biggest risks",
      "bullets": [
        "Bitcoin price and hashprice.",
        "Execution of the move into AI infrastructure.",
        "Profit swings from marking bitcoin to market.",
        "Dilution from share issuance to fund growth."
      ]
    },
    {
      "id": "bear-thesis",
      "title": "The strongest case against the business",
      "paras": [
        "MARA's reported profits are driven by bitcoin's price, not by operations, and mining revenue keeps falling. Its AI plans are still early compared with peers that have signed long leases. The counterpoint is its power base and strong liquidity after repaying debt."
      ]
    },
    {
      "id": "scores",
      "title": "Business scorecard",
      "scores": [
        [
          "Business quality",
          4,
          "Commodity mining"
        ],
        [
          "Economic moat",
          5,
          "Power scale"
        ],
        [
          "Management",
          6,
          "Pivoting later than peers"
        ],
        [
          "Financial health",
          7,
          "Loans repaid, large reserves"
        ],
        [
          "Growth potential",
          6,
          "AI conversion optional"
        ],
        [
          "Disruption resistance",
          4,
          "Bitcoin price exposure"
        ]
      ]
    }
  ],
  "sources": [
    {
      "label": "MARA Q3 2026 Form 10-Q (SEC)",
      "href": "https://www.sec.gov/Archives/edgar/data/0001507605/000150760526000028/mara-20260930.htm"
    },
    {
      "label": "MARA Q3 2026 shareholder letter (SEC 8-K)",
      "href": "https://www.sec.gov/Archives/edgar/data/0001507605/000150760526000026/q326shareholderletter.htm"
    },
    {
      "label": "MARA posts $634 million Q3 net profit, sells 13,597 BTC (The Block)",
      "href": "https://theblock.co/news/business/2026-11-09-mara-q3-earnings-net-profit-bitcoin-sale-ai-pivot-436950"
    },
    {
      "label": "MARA Q3 2026 earnings summary (Quartr)",
      "href": "https://quartr.com/events/mara-holdings-inc-mara-q3-2026_onq7kAkn"
    }
  ]
};
