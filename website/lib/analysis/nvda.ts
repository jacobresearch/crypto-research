// NVIDIA business analysis, as of 1 January 2027. No valuation or buy/sell view.
// Figures come from NVIDIA's filings and the public sources listed in `sources`. Pure data, rendered by app/companies/[ticker]/analysis.

import type { StockAnalysis } from "./types";

export const NVDA: StockAnalysis = {
  ticker: "NVDA",
  name: "NVIDIA",
  asOf: "1 January 2027",
  summary:
    "The best business in semiconductors: it sells the chips, networking and software most AI is built on, with 66% operating margins and revenue that nearly doubled this year. Three things now matter more than demand: governance has failed badly and is under federal investigation, customers are increasingly buying with NVIDIA's own financing help, and Google's custom chips are arriving in volume. The business is strong; the question is how long earnings at this level last.",
  stats: [
    { label: "Market value", value: "$3.24T", note: "24.06bn shares" },
    { label: "Revenue, last 12 months", value: "$361.8B", note: "+98.7% in the first 9 months" },
    { label: "Operating margin", value: "66%", note: "last 12 months" },
    { label: "Free cash flow", value: "$149B", note: "last 12 months" },
  ],
  sections: [
    {
      id: "business",
      title: "Business model and revenue streams",
      paras: [
        "NVIDIA designs the processors, networking and software that train and run AI models, and sells them mostly as complete rack-scale systems built by partners. It owns no factories: TSMC makes the chips, and server makers assemble the racks. Its customers are the large cloud companies, AI labs, a growing set of rented-compute providers (neoclouds), enterprises and governments.",
        "Data centres are 93% of revenue. In the third quarter of fiscal 2027 (to 25 October 2026), Data Center revenue was $107.6B, up 110% on a year earlier, split between hyperscale cloud companies ($60.1B) and AI clouds, industry and enterprise ($47.5B). Edge Computing, which takes in gaming PCs, workstations, cars and robots, was $8.2B, up 42%.",
        "Within data centres the money comes from GPUs, the networking that joins thousands of them (NVLink, InfiniBand and Ethernet switches, network cards), and increasingly CPUs: management expects CPU revenue to more than double in fiscal 2028 as Meta, CoreWeave and OpenAI adopt its Vera chip. Software (CUDA is free; NVIDIA AI Enterprise is licensed) is small in revenue but central to the moat.",
      ],
      table: {
        caption: "Revenue by market, Q3 fiscal 2027 against Q3 fiscal 2026 (US$ billions)",
        head: ["Market", "Q3 FY27", "Q3 FY26", "Change"],
        rows: [
          ["Data Center: hyperscale", "60.1", "35.1", "+71%"],
          ["Data Center: AI clouds, industrial and enterprise", "47.5", "16.1", "+195%"],
          ["Data Center total", "107.6", "51.2", "+110%"],
          ["Edge Computing", "8.2", "5.8", "+42%"],
          ["Total", "115.8", "57.0", "+103%"],
        ],
        note: "NVIDIA 10-Q for the quarter to 25 October 2026.",
      },
    },
    {
      id: "moat",
      title: "Competitive advantages and the moat",
      paras: [
        "The moat has four layers. First, software: nearly two decades of CUDA libraries, tools and developer habit mean most AI code is written for NVIDIA first. Second, the system: NVIDIA sells the GPU, CPU, memory design, interconnect and networking as one tuned rack, so a rival must match all of it, not one chip. Third, supply: it has committed $390B to suppliers for capacity, locking up advanced packaging and high-bandwidth memory that competitors also need. Fourth, pace: a new architecture every year (Blackwell, then Vera Rubin, which has shipped) keeps the performance gap open.",
        "The moat is wide but narrowing at the top of the market. Its largest customers have the money and the reason to build their own chips, and they are doing it. Google is expected to make about as many AI chips as NVIDIA in 2027: UBS forecasts 9.0 million TPUs against 8.8 million NVIDIA GPUs, JPMorgan 9.5 million against 10.3 million. Per chip, NVIDIA is still far ahead (35 petaflops of training performance for Rubin against 12.6 for Google's TPU 8t), and chip counts are not revenue. But Meta has agreed to rent most of the TPU capacity of Crux AI, Google's venture with Blackstone, for 2027, and OpenAI and Anthropic have reportedly ordered TPUs too.",
        "Durability: strong in the broad market (enterprise, sovereign AI, neoclouds, robotics), where no one else offers the full stack; weaker with the five or six largest buyers, who can run their own chips on their own workloads. Expect share to fall at the top and the price premium to narrow over ten years, not the franchise to break.",
      ],
    },
    {
      id: "tam",
      title: "Addressable market, penetration and runway",
      paras: [
        "Management puts annual AI infrastructure spending at $3 trillion to $4 trillion by the end of the decade. On NVIDIA's own estimate, it captures roughly $35B of every $50B spent on a gigawatt of AI data centre, about 70%, because the chips are the largest cost. Treat the market size as a ceiling, not a forecast: it is the seller's number, and it assumes the customers' own returns justify the spending.",
        "Penetration is already high. Fiscal 2027 revenue should be about $424B (nine months reported plus the $130B fourth-quarter outlook), and fiscal 2028 consensus is $727B. NVIDIA guides to about 75% growth in fiscal 2028. On the $3 trillion to $4 trillion market, that is around a fifth of total spending, so the runway from here depends on the market itself growing, not on NVIDIA taking more of it.",
        "Secular drivers: inference (running models) is growing faster than training and needs more compute per user as models reason and act as agents; physical AI (robots, cars, factories) is on track for more than $25B of revenue this fiscal year; and governments want domestic AI capacity. The constraint is less demand than power, data centre readiness and customers' access to capital, all three named in NVIDIA's own outlook.",
      ],
    },
    {
      id: "expansion",
      title: "Where it can realistically expand",
      bullets: [
        "CPUs: Vera is NVIDIA's first fully custom data centre CPU, sold standalone as well as inside its racks. A credible multi-billion-dollar line against Intel, AMD and Arm chips designed by the cloud companies themselves.",
        "Networking and optics: switches, network cards and co-packaged optics already sell with every rack. As clusters grow to hundreds of thousands of chips, networking grows faster than compute.",
        "Physical AI: robotics (Isaac, Jetson Thor), self-driving (Hyperion, Drive) and industrial simulation (Omniverse, Cosmos). Real but slow: automotive design cycles run five years or more.",
        "Enterprise software and services: licensed software, reference designs for companies building their own AI factories, and an agent safety platform. Small today; it would raise the quality of revenue if it grows.",
        "Telecoms (AI-RAN with Nokia and T-Mobile) and scientific computing. Less likely to matter at NVIDIA's scale: niches rather than new legs.",
        "Not realistic: China. A new US law bans its advanced chips there for at least 18 months, and NVIDIA has stopped even the chips it was allowed to sell.",
      ],
    },
    {
      id: "swot",
      title: "SWOT",
      swot: {
        strengths: [
          "Full-stack platform (chips, systems, networking, software) that no rival matches end to end",
          "66% operating margin and about $149B of free cash flow in the last 12 months",
          "Annual product cadence; Vera Rubin shipped on schedule",
          "Net cash, AA- credit rating, $227B of buyback authorisation left",
        ],
        weaknesses: [
          "Four material weaknesses in internal controls; the auditor's prior opinion on controls can no longer be relied on",
          "Founder-CEO resigned and was reinstated within 11 days; investigations into his relationships continue",
          "Revenue concentrated in a few buyers; top five US customers are 76% of US revenue",
          "Growing role financing its own demand: $118B of guarantees and $110B of equity stakes in customers and partners",
        ],
        opportunities: [
          "Inference and agentic AI expanding compute needs per user",
          "CPUs, networking and physical AI as new revenue lines",
          "Sovereign AI and enterprise AI factories beyond the big clouds",
          "A $227B buyback authorisation funded from free cash flow",
        ],
        threats: [
          "Google TPUs and other custom chips reaching NVIDIA-scale volumes in 2027",
          "An AI capex pause: hyperscalers' own free cash flow turned negative in Q3 2026",
          "SEC, Justice Department, Commerce and state investigations; possible export-control fines",
          "US-China escalation: new export law, possible Chinese rare-earth retaliation, Taiwan",
        ],
      },
    },
    {
      id: "management",
      title: "Management, execution and insider ownership",
      paras: [
        "Execution has been exceptional. Revenue went from $27B in fiscal 2023 to $216B in fiscal 2026 and should roughly double again this year; the third quarter beat the company's own outlook by $7.8B. The product roadmap has held through the turmoil.",
        "Governance has not. Jensen Huang, co-founder and CEO for 33 years, resigned on 12 November 2026 and was reinstated on 23 November after the board said it was satisfied with his candour and had received input from senior US government officials that his return posed no national-security risk. The company is now under investigation by the SEC, the Justice Department, the Commerce Department and several states over Megaspeed (a former Singapore partner), export controls, Huang's relationships, internal controls and disclosures. It disclosed four material weaknesses in its controls, filed its quarterly report late, and created a chair of the board (Harvey Jones), a chief compliance officer role and a national-security committee. S&P cut its credit rating to AA- with a negative outlook, citing management and governance, not finances.",
        "Insiders own about 3.7% of the shares, most of it Huang's, so incentives are aligned with shareholders. The issue is key-person dependence combined with weakened oversight: the company's value is tied to one person whose judgement the board itself has had to review.",
      ],
    },
    {
      id: "balance-sheet",
      title: "Balance sheet, cash, debt, SBC and dilution",
      paras: [
        "On the face of it, a fortress: $53.5B of cash and marketable debt securities against $32.4B of debt, which runs to 2060 at coupons of 1.55% to 5.625%. There is no cash burn; the business produced $113.7B of free cash flow in nine months.",
        "The risk is off the balance sheet. NVIDIA has guaranteed up to $118B of other companies' obligations if they default, $105B of it backing SB Energy's data centre campus in Ohio, leased to an OpenAI affiliate. It has $518B of future purchase and other commitments ($222B due within 12 months), including $390B of supply and capacity commitments, $74B of data centre leases not yet started, $32B of commitments to buy cloud capacity from neoclouds, and $20B of equity investment commitments. It also holds $109.7B of equity stakes, up from $35.1B in January. None has cost money yet, and partners have put $712M in escrow. But in a downturn these turn from growth support into losses.",
        "Stock-based compensation was $6.0B in nine months, 2.1% of revenue, and is more than offset by buybacks: the share count fell 1.1% over the year. NVIDIA bought 303 million shares for $62.1B in the first nine months, an average of about $205 a share.",
      ],
      table: {
        caption: "Financial position, 25 October 2026 (US$ billions)",
        head: ["Item", "Amount"],
        rows: [
          ["Cash and marketable debt securities", "53.5"],
          ["Equity stakes (marketable 44.2, non-marketable 65.5)", "109.7"],
          ["Debt", "32.4"],
          ["Guarantees of others' obligations (maximum)", "118.0"],
          ["Future purchase and other commitments", "518"],
          ["of which supply and capacity", "390"],
          ["Buyback authorisation remaining", "227.3"],
        ],
        note: "NVIDIA 10-Q, filed 9 December 2026.",
      },
    },
    {
      id: "quality",
      title: "Earnings quality, ROIC, operating leverage and margins",
      paras: [
        "Returns are extraordinary: after-tax operating profit of about $200B over the last 12 months on about $116B of operating capital (receivables, inventory, plant and goodwill, less payables) is a return on invested capital above 150%. Operating leverage is visible: third-quarter revenue rose 103% while operating expenses rose 57%, taking the operating margin to 67%.",
        "Earnings quality is good but weakening. In nine months, operating cash flow was 67% of net income and free cash flow 62%, because receivables more than doubled to $81.0B (revenue rose 99%) and inventory rose 86% to $39.7B. Net income also includes $25.6B of other income, mostly gains on equity stakes, about 12% of pre-tax profit. Some of those stakes are in customers, which makes part of the profit circular.",
        "Pricing power is still intact: gross margin was 74.8% in the third quarter. It is guided down to 71% to 72% in the fourth, which management calls the bottom, and 72% to 73% for fiscal 2028. Over ten years, expect gross margin in the high 60s and operating margin in the 50s as custom chips cap pricing with the largest buyers. That is still one of the best margin structures in hardware.",
      ],
      table: {
        caption: "Quality checks, first nine months of fiscal 2027",
        head: ["Measure", "Value"],
        rows: [
          ["Operating cash flow / net income", "67%"],
          ["Free cash flow / net income", "62%"],
          ["Other income as share of pre-tax profit", "11.6%"],
          ["Receivables growth since January", "+111%"],
          ["Inventory growth since January", "+86%"],
          ["Stock-based compensation / revenue", "2.1%"],
          ["Return on operating capital, last 12 months", "~173%"],
        ],
        note: "Computed from the 10-Q; return on capital uses a 16.5% tax rate.",
      },
    },
    {
      id: "customers",
      title: "Customers, predictability, unit economics and share",
      paras: [
        "Concentration is high but improving. In the third quarter, three direct customers accounted for 14%, 11% and 11% of revenue (36% together), against four at 22%, 15%, 13% and 11% (61%) a year earlier. Direct customers are often server makers buying on behalf of cloud companies, so end demand is more concentrated than this suggests: the top five US customers were 76% of US revenue, and two customers owed 35% of receivables.",
        "Predictability is low by design. NVIDIA sells hardware in large orders, not subscriptions; its contract liabilities are only $4.9B against quarterly revenue of $116B. Visibility comes from customers' capex plans and supply commitments, which can be cut. Retention is effectively 100% among the big buyers so far, but they are multi-sourcing.",
        "Unit economics are exceptional: a 75% gross margin on systems that customers resell as compute. The risk is at the customer: if rented GPU prices fall, as secondhand markets suggest after recent order cancellations, neoclouds' returns fall, and some of them are financed with NVIDIA's guarantees. NVIDIA still takes most of the money spent on AI accelerators, but its share of units is falling as TPUs and other custom chips ramp.",
      ],
    },
    {
      id: "risks",
      title: "The biggest risks",
      bullets: [
        "Regulatory: investigations by the SEC, the Justice Department, the Commerce Department and states; possible export-control fines NVIDIA calls reasonably possible and potentially material; new securities class actions and derivative suits; unremediated control weaknesses.",
        "Macroeconomic: the build-out depends on customers' capital. Hyperscalers' capex rose 108% in Q3 2026 while their combined free cash flow turned negative (−$31.8B), so more of the spending is now financed by debt. Rising rates (the Fed raised in December) raise that cost.",
        "Geopolitical: the Export Controls Modernization Act bans advanced chips to China for at least 18 months and adds chip tracking and remote-access rules; China may retaliate with rare-earth curbs; all leading-edge chips are made in Taiwan.",
        "Competitive: Google TPUs at NVIDIA-scale volumes, Amazon Trainium, Broadcom-designed custom chips for Meta and OpenAI, and AMD, whose data centre GPUs are gaining customers.",
        "Financial: $118B of guarantees, $518B of commitments and a doubling of receivables mean a slowdown would hit NVIDIA harder than in past cycles, when it financed none of its customers.",
      ],
    },
    {
      id: "bear-thesis",
      title: "The strongest case against the business",
      paras: [
        "The steelman: NVIDIA's earnings are peak-cycle earnings, inflated by a capital-spending boom its customers can no longer fund from cash flow, and increasingly financed by NVIDIA itself through guarantees, equity stakes, cloud-capacity purchases and longer payment terms. When the boom pauses, as every hardware boom has, revenue falls, the $390B of supply commitments turns into inventory, the guarantees are called and the equity stakes are written down, all at once. Meanwhile its biggest customers have built credible alternatives, so when demand returns NVIDIA gets a smaller share at lower margins. And the company is run by a founder whose conduct is part of federal investigations, with controls its own filings call ineffective.",
        "Legitimate: cyclicality and customer financing are real and new; the receivables, guarantees and equity stakes are the clearest warning signs in the filings. Custom chips at Google-scale volumes are real and will cap pricing with the largest buyers. Governance risk is real and unresolved, and a large export-control fine is possible.",
        "Exaggerated: China is already out of the numbers (the outlook assumes no China data centre compute revenue, and Hopper sales to China were $2.4B of $115.8B last quarter). The distributor cancellations rest on one unnamed source and concern the channel, not the cloud companies that buy most of the output. Chip counts overstate the TPU threat: per chip, Rubin is nearly three times as fast, and NVIDIA still sells into every cloud, including Google's.",
      ],
    },
    {
      id: "blind-spots",
      title: "What the optimistic view could be missing",
      bullets: [
        "Guidance two years out is unusual and was given while supply, not demand, was the constraint. If supply catches up, pricing, not volume, becomes the variable.",
        "Reinstating the CEO removed one risk and created another: the investigations continue, and their findings could force changes the board has so far avoided.",
      ],
    },
    {
      id: "scores",
      title: "Business scorecard",
      scores: [
        ["Business quality", 9, "Full-stack leader with 66% operating margins"],
        ["Economic moat", 7, "Wide in the broad market, narrowing with the largest buyers"],
        ["Management", 5, "Exceptional execution, failed governance"],
        ["Capital allocation", 6, "Buybacks at ~$205; growing customer financing"],
        ["Financial health", 8, "Net cash and AA-, but $118B of guarantees"],
        ["Growth potential", 8, "~75% guided for FY28; slower and cyclical after"],
        ["Profitability potential", 8, "Margins stay high but have peaked"],
        ["Disruption resistance", 6, "Custom chips are the live threat"],
      ],
    },
  ],
  sources: [
    { label: "NVIDIA Q3 fiscal 2027 results (8-K, 17 November 2026)", href: "https://www.sec.gov/Archives/edgar/data/0001045810/000104581026000088/q3fy27pr.htm" },
    { label: "NVIDIA 10-Q for the quarter to 25 October 2026 (filed 9 December 2026)", href: "https://www.sec.gov/Archives/edgar/data/0001045810/000104581026000101/nvda-20261025.htm" },
    { label: "NVIDIA CEO transition (8-K, 12 November 2026)", href: "https://www.sec.gov/Archives/edgar/data/0001045810/000104581026000082/nvidiaannouncesceotransiti.htm" },
    { label: "NVIDIA reinstates Jensen Huang (8-K, 23 November 2026)", href: "https://www.sec.gov/Archives/edgar/data/0001045810/000104581026000090/nov23pressrelease.htm" },
    { label: "Q3 fiscal 2027 earnings call transcript", href: "https://s201.q4cdn.com/141608511/files/content_files/NVDA-3Q27-Earnings-Transcript.pdf" },
    { label: "Statistics and consensus estimates (StockAnalysis, S&P Global data)", href: "https://stockanalysis.com/stocks/nvda/statistics/" },
    { label: "S&P cuts NVIDIA to AA- (22 December 2026)", href: "https://stockanalysis.com/news/nvidia-credit-rating-cut-sp-aa-minus/" },
    { label: "What is in the Export Controls Modernization Act (NPR)", href: "https://www.opb.org/article/2026/12/22/heres-whats-in-the-new-bill-limiting-nvidia-chip-sales-to-china/" },
    { label: "Google expects to match NVIDIA on AI chip volume in 2027 (TNW, on Reuters)", href: "https://thenextweb.com/news/google-ai-chips-tpu-match-nvidia-volume-2027" },
    { label: "NVIDIA distributors see cancellations (24/7 Wall St., on Reuters)", href: "https://247wallst.com/investing/2026/12/30/nvidia-stock-is-still-down-25-in-2026-and-now-its-distributors-are-seeing-cancellations/" },
  ],
};
