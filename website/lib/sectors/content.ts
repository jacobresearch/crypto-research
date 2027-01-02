import type { SectorContent } from "./types";
import { chartHref, sectionHref } from "./views";

const c = (slug: string, title: string) => ({ label: title, href: chartHref(slug, title) });

// Sector overviews: the plain-English explainer, the value chain with its
// companies, supply and demand, and what to watch. Figures live in the charts,
// so nothing here needs updating when the data moves.
export const sectorContent: SectorContent[] = [
  {
    slug: "ai",
    explainer: [
      {
        heading: "What it is",
        text: "Artificial intelligence here means machine-learning models, above all large language models, that learn patterns from huge amounts of data and then generate text, code, images and decisions. The industry is the chain of companies that build, run and sell them.",
      },
      {
        heading: "How it works",
        text: "A model is trained once on thousands of specialised chips in a data centre, at a cost that now runs to hundreds of millions of dollars for the largest. It is then served to users, and every answer (inference) needs computing power again, so usage drives ongoing demand for chips, data centres and electricity.",
      },
      {
        heading: "Where value is made",
        text: "So far most of the profit sits at the bottom of the chain: chipmakers and the cloud companies renting out computing power. The open question is whether model developers and software companies can earn enough from users to justify the capital being spent below them.",
      },
    ],
    valueChain: [
      {
        layer: "Semiconductors",
        text: "The chips that train and run models, the memory beside them and the factories that make them.",
        companies: [
          { name: "NVIDIA", ticker: "NVDA", note: "GPUs and the CUDA software most AI is built on" },
          { name: "AMD", ticker: "AMD", note: "Instinct GPUs, the main merchant alternative to NVIDIA" },
          { name: "Broadcom", ticker: "AVGO", note: "Custom AI chips for hyperscalers and data centre networking" },
          { name: "TSMC", ticker: "TSM", note: "Manufactures most leading-edge AI chips" },
          { name: "ASML", ticker: "ASML", note: "The only maker of EUV lithography machines" },
          { name: "SK hynix", ticker: "000660.KS", note: "High-bandwidth memory for AI accelerators" },
          { name: "Micron", ticker: "MU", note: "High-bandwidth memory and DRAM" },
          { name: "Cerebras", ticker: "CBRS", note: "Wafer-scale AI chips, used mostly for inference; listed in May 2026" },
          { name: "SanDisk", ticker: "SNDK", note: "Flash memory and data centre storage drives" },
        ],
        charts: [
          c("ai", "AI accelerator shipments"),
          c("ai", "Who buys NVIDIA's data centre chips"),
          c("ai", "NVIDIA and AMD in data centres"),
        ],
      },
      {
        layer: "Physical infrastructure",
        text: "Data centre buildings, power, cooling and networking.",
        companies: [
          { name: "Vertiv", ticker: "VRT", note: "Power and cooling equipment for data centres" },
          { name: "Schneider Electric", ticker: "SU.PA", note: "Electrical and power management equipment" },
          { name: "Arista Networks", ticker: "ANET", note: "Networking switches inside AI clusters" },
          { name: "Equinix", ticker: "EQIX", note: "Data centre space and interconnection" },
          { name: "Digital Realty", ticker: "DLR", note: "Data centre space leased to cloud companies" },
          { name: "Lumentum", ticker: "LITE", note: "Lasers and optical modules that link GPUs; agreed in November 2026 to be bought by Marvell" },
          { name: "TeraWulf", ticker: "WULF", note: "Bitcoin mining sites converted to AI data centres for tenants" },
          { name: "Hut 8", ticker: "HUT", note: "Bitcoin miner building AI data centre campuses on its land and power" },
        ],
        charts: [
          c("ai", "Increasing data-centre capacity"),
          c("ai", "US data centre construction spending"),
          c("ai", "Energy needed for AI"),
        ],
      },
      {
        layer: "Cloud and compute",
        text: "Companies that buy the chips and rent out computing power, and the largest spenders on AI infrastructure.",
        companies: [
          { name: "Microsoft", ticker: "MSFT", note: "Azure, and OpenAI's largest backer" },
          { name: "Amazon", ticker: "AMZN", note: "AWS and its own Trainium chips" },
          { name: "Alphabet", ticker: "GOOGL", note: "Google Cloud and its own TPU chips" },
          { name: "Oracle", ticker: "ORCL", note: "Oracle Cloud Infrastructure, building capacity for model developers" },
          { name: "CoreWeave", ticker: "CRWV", note: "Specialist GPU cloud" },
          { name: "Nebius", ticker: "NBIS", note: "GPU cloud for AI training and inference" },
          { name: "IREN", ticker: "IREN", note: "Bitcoin miner turned AI cloud, renting GPU capacity to large customers" },
        ],
        charts: [c("ai", "Hyperscaler free cash flow"), c("ai", "Where the AI capex goes"), c("ai", "Capex as a share of revenue")],
      },
      {
        layer: "Foundation models",
        text: "Labs that train the large models and sell access to them.",
        companies: [
          { name: "OpenAI", note: "GPT models and ChatGPT; private" },
          { name: "Anthropic", ticker: "ANT", note: "Claude models; listed in November 2026" },
          { name: "Google DeepMind", ticker: "GOOGL", note: "Gemini models, part of Alphabet" },
          { name: "Meta", ticker: "META", note: "Llama models, used across its own apps" },
          { name: "Mistral AI", note: "European developer of open-weight models; private" },
          { name: "DeepSeek", note: "Chinese developer of open-weight models; private" },
        ],
        charts: [c("ai", "Training larger and more capable models"), c("ai", "Allocating additional compute to reasoning")],
      },
      {
        layer: "Data and tooling",
        text: "Data platforms and the software that connects models to company systems and agents.",
        companies: [
          { name: "Databricks", note: "Data and AI platform; private" },
          { name: "Snowflake", ticker: "SNOW", note: "Cloud data platform" },
          { name: "Palantir", ticker: "PLTR", note: "AI platforms for government and enterprise" },
        ],
        charts: [c("ai", "MCP servers in the official registry")],
      },
      {
        layer: "Applications",
        text: "Software sold to businesses and consumers with AI built in, where the spending below has to earn its return.",
        companies: [
          { name: "Microsoft", ticker: "MSFT", note: "Copilot across Office and GitHub" },
          { name: "Salesforce", ticker: "CRM", note: "Agentforce agents for sales and service" },
          { name: "ServiceNow", ticker: "NOW", note: "AI agents for IT and business workflows" },
          { name: "Adobe", ticker: "ADBE", note: "Firefly image and video generation in creative software" },
        ],
        charts: [c("ai", "How much of the work Claude does on its own"), c("ai", "Enterprise AI adoption in Europe")],
      },
    ],
    supply: [
      c("ai", "AI accelerator shipments"),
      c("ai", "Developing better semiconductor architectures"),
      c("ai", "Increasing data-centre capacity"),
      c("ai", "US data centre construction spending"),
      c("ai", "Energy needed for AI"),
    ],
    demand: [
      c("ai", "Enterprise AI adoption in Europe"),
      c("ai", "How much of the work Claude does on its own"),
      c("ai", "Paid APIs for agents: x402 calls"),
      c("ai", "AI agents registered on-chain"),
      c("ai", "AWS and Google Cloud revenue"),
      { label: "AI subscriptions (coming)" },
    ],
    watch: [
      "Capex guidance each earnings season against free cash flow at the five hyperscalers.",
      "Whether data centre construction and power supply keep up with chip shipments.",
      "Signs that revenue from models and AI software is catching up with the spending.",
    ],
  },
  {
    slug: "macro",
    chainLabel: "How it connects",
    directoryLabel: "Institutions",
    explainer: [
      {
        heading: "What it is",
        text: "Macro is the economy as a whole: growth, inflation, interest rates, government debt, trade and currencies. It sets the price of money that every other sector on this site is valued against.",
      },
      {
        heading: "How it works",
        text: "Central banks set short-term interest rates; markets set long-term ones from expected inflation, growth and government borrowing. Slower forces sit underneath: ageing populations raise pension and health spending, and trade and currency choices shift as countries rethink who they depend on.",
      },
      {
        heading: "Why it matters",
        text: "Higher long-term yields make future profits worth less today, which hits long-duration assets such as technology stocks and crypto hardest. Structural pressures on budgets and trade tend to push yields and inflation up over years, not months.",
      },
    ],
    valueChain: [
      {
        layer: "Policy",
        text: "Central banks set short-term rates and manage their balance sheets.",
        companies: [
          { name: "Federal Reserve", note: "US central bank" },
          { name: "European Central Bank", note: "Euro area central bank" },
          { name: "Bank of England", note: "UK central bank" },
          { name: "Bank of Japan", note: "Japan's central bank" },
        ],
        charts: [{ label: "US Treasury yields", href: sectionHref("macro", "yields") }],
      },
      {
        layer: "Government finance",
        text: "Budgets, borrowing and the long-run cost of pensions and health care.",
        companies: [
          { name: "US Treasury", note: "Issues US government debt" },
          { name: "IMF", note: "Tracks and lends to governments" },
        ],
        charts: [
          c("macro", "Pensions are taking a bigger share of GDP"),
          c("macro", "Governments are spending more on health"),
          c("macro", "Fewer workers, more retirees"),
        ],
      },
      {
        layer: "Trade and currencies",
        text: "How much countries trade, and which currencies they save and settle in.",
        companies: [
          { name: "Bank for International Settlements", note: "Central banks' bank and research body" },
          { name: "People's Bank of China", note: "China's central bank" },
        ],
        charts: [
          c("macro", "World trade as a share of GDP"),
          c("macro", "Which currencies central banks hold"),
          c("macro", "Dollar stablecoins"),
        ],
      },
    ],
    watch: [
      "The 10-year Treasury yield and whether moves come from inflation expectations or real yields.",
      "Pension and health spending as populations age.",
      "The dollar's share of reserves against dollar stablecoin growth.",
    ],
  },
  {
    slug: "robotics",
    explainer: [
      {
        heading: "What it is",
        text: "Robots are machines that sense their surroundings and move to do physical work: industrial arms in factories, mobile robots in warehouses, surgical systems, autonomous vehicles and, newest, humanoids.",
      },
      {
        heading: "How it works",
        text: "A robot combines sensors (cameras, lidar, force sensors), motion parts (motors, precision gearboxes, actuators) and control software. Recent progress in AI models is giving robots more general skills, which could widen them from repetitive factory tasks to varied work.",
      },
      {
        heading: "Where value is made",
        text: "Japanese and European makers and their component suppliers earn most of today's industrial robot profits, with China now the largest buyer and a fast-growing maker. Physical AI could shift value towards the companies that supply robot intelligence and to whoever makes humanoids at scale.",
      },
    ],
    valueChain: [
      {
        layer: "Intelligence",
        text: "AI models and computing for perception and decision-making.",
        companies: [
          { name: "NVIDIA", ticker: "NVDA", note: "Jetson robot computers and Isaac simulation software" },
          { name: "Google DeepMind", ticker: "GOOGL", note: "Gemini Robotics models, part of Alphabet" },
          { name: "Physical Intelligence", note: "General-purpose robot models, including π1; private" },
          { name: "OpenAI", note: "GPT models that independent testers have run on real robot arms; private" },
        ],
      },
      {
        layer: "Training data and simulation",
        text: "World models, simulators and human-behaviour data used to train robots before they touch the real world.",
        companies: [
          { name: "NVIDIA", ticker: "NVDA", note: "Isaac simulation and Cosmos world models" },
          { name: "World Labs", note: "World models; AMD agreed to buy it for about $8.2B in September 2026" },
          { name: "Figure AI", note: "Trains its Helix models on a dataset of recorded human behaviour; private" },
        ],
      },
      {
        layer: "Sensing",
        text: "Cameras, lidar and vision systems.",
        companies: [
          { name: "Cognex", ticker: "CGNX", note: "Machine vision for factories" },
          { name: "Keyence", ticker: "6861.T", note: "Sensors and vision systems" },
          { name: "Hesai", ticker: "HSAI", note: "Lidar sensors" },
        ],
      },
      {
        layer: "Motion and control",
        text: "Precision gearboxes, motors and controllers.",
        companies: [
          { name: "Harmonic Drive Systems", ticker: "6324.T", note: "Strain-wave gears for robot joints" },
          { name: "Nabtesco", ticker: "6268.T", note: "Precision reduction gears" },
        ],
      },
      {
        layer: "Robot makers",
        text: "Industrial and collaborative robots.",
        companies: [
          { name: "FANUC", ticker: "6954.T", note: "Industrial robots and factory automation" },
          { name: "Yaskawa", ticker: "6506.T", note: "Industrial robots and motion control" },
          { name: "Teradyne", ticker: "TER", note: "Universal Robots collaborative arms" },
          { name: "Intuitive Surgical", ticker: "ISRG", note: "da Vinci surgical robots" },
        ],
        charts: [
          c("robotics", "Japanese robot orders and production"),
          c("robotics", "What Japanese robots are used for"),
          c("robotics", "Who exports industrial robots"),
          c("robotics", "Margins at US robotics companies"),
        ],
      },
      {
        layer: "Humanoids and autonomy",
        text: "General-purpose humanoids and self-driving systems.",
        companies: [
          { name: "Tesla", ticker: "TSLA", note: "Optimus humanoid and self-driving software" },
          { name: "Figure AI", note: "Humanoid robots; private" },
          { name: "Unitree", note: "Chinese maker of legged and humanoid robots; listed in Shanghai since August 2026" },
          { name: "AGIBOT", note: "The largest humanoid shipper in Q3 2026, by Counterpoint's count; private" },
          { name: "UBTech", ticker: "9880.HK", note: "Chinese humanoid maker" },
          { name: "Agility Robotics", ticker: "AGLT", note: "Digit humanoids; listed on Nasdaq since November 2026" },
          { name: "Boston Dynamics", note: "Atlas humanoid; owned by Hyundai Motor Group" },
          { name: "Waymo", ticker: "GOOGL", note: "Driverless taxis, part of Alphabet" },
          { name: "Baidu Apollo Go", ticker: "BIDU", note: "Driverless taxis in China and abroad" },
          { name: "Anduril", note: "Autonomous defence systems; private" },
          { name: "Aurora Innovation", ticker: "AUR", note: "Self-driving trucks on US highways" },
        ],
      },
      {
        layer: "Deployment",
        text: "Warehouses, logistics and factories putting robots to work.",
        companies: [
          { name: "Amazon", ticker: "AMZN", note: "The largest fleet of warehouse robots" },
          { name: "Symbotic", ticker: "SYM", note: "Warehouse automation systems" },
        ],
        charts: [c("macro", "US spending on building factories")],
      },
    ],
    supply: [c("robotics", "Japanese robot orders and production"), c("robotics", "Who exports industrial robots")],
    demand: [c("robotics", "What Japanese robots are used for"), c("macro", "US spending on building factories")],
    watch: [
      "Japanese orders against production: orders lead, so a gap shows where demand is heading.",
      "Whether humanoid makers move from pilots to paid deployments.",
      "China's share of robot production and exports.",
    ],
  },
  {
    slug: "crypto",
    explainer: [
      {
        heading: "What it is",
        text: "Crypto assets are digital tokens recorded on public blockchains, shared ledgers kept by many computers instead of one company. Bitcoin is a scarce digital asset; networks such as Ethereum and Solana also run programs that hold and move money.",
      },
      {
        heading: "How it works",
        text: "Miners or stakers add transactions to the ledger and earn new tokens and fees. Most trading happens on centralised exchanges, much of it in leveraged derivatives, while on-chain exchanges and lending protocols run as code without a company in the middle.",
      },
      {
        heading: "Where value is made",
        text: "Exchanges and brokers earn trading fees, issuers and asset managers earn on ETFs and stablecoin reserves, and networks earn transaction fees. Institutional access through ETFs and companies holding crypto has become a large source of demand.",
      },
    ],
    valueChain: [
      {
        layer: "Networks",
        text: "The blockchains themselves, secured by miners or stakers.",
        companies: [
          { name: "Bitcoin", note: "The largest crypto asset, secured by mining" },
          { name: "Ethereum", note: "The largest network for applications and stablecoins" },
          { name: "Solana", note: "High-throughput network for trading and payments" },
        ],
        charts: [c("crypto", "Bitcoin and the market")],
      },
      {
        layer: "Mining and staking",
        text: "Companies that secure networks in exchange for new tokens and fees.",
        companies: [
          { name: "MARA Holdings", ticker: "MARA", note: "Bitcoin miner" },
          { name: "Riot Platforms", ticker: "RIOT", note: "Bitcoin miner" },
          { name: "Lido", note: "Liquid staking protocol for Ethereum" },
          { name: "IREN", ticker: "IREN", note: "Mining, with a growing AI cloud business" },
          { name: "TeraWulf", ticker: "WULF", note: "Mining sites being converted to AI data centres" },
          { name: "Hut 8", ticker: "HUT", note: "Mining, with its land and power increasingly leased for AI" },
        ],
      },
      {
        layer: "Exchanges and brokers",
        text: "Where most crypto is bought, sold and traded with leverage.",
        companies: [
          { name: "Binance", note: "The largest exchange by volume; private" },
          { name: "Coinbase", ticker: "COIN", note: "Largest US exchange and Base network" },
          { name: "Bullish", ticker: "BLSH", note: "Institutional exchange and owner of CoinDesk" },
          { name: "Robinhood", ticker: "HOOD", note: "Retail broker with crypto trading" },
          { name: "Hyperliquid", note: "The largest on-chain derivatives exchange" },
        ],
        charts: [
          c("crypto", "Where crypto trades"),
          c("crypto", "The largest exchanges"),
          c("crypto", "The largest on-chain exchanges"),
          c("crypto", "Derivatives open interest"),
        ],
      },
      {
        layer: "Institutions and treasuries",
        text: "ETF issuers and companies holding crypto on their balance sheets.",
        companies: [
          { name: "BlackRock", ticker: "BLK", note: "iShares Bitcoin and Ethereum ETFs" },
          { name: "Strategy", ticker: "MSTR", note: "The largest corporate holder of bitcoin" },
          { name: "Galaxy Digital", ticker: "GLXY", note: "Trading, asset management and mining" },
        ],
        charts: [{ label: "Company holders", href: sectionHref("crypto", "institutions") }],
      },
      {
        layer: "Crypto and AI",
        text: "Networks selling computing and AI inference for crypto payments.",
        companies: [
          { name: "Venice", note: "Private AI platform with its own VVV token" },
          { name: "Bittensor", note: "Network of subnets rewarding AI work" },
        ],
        charts: [c("crypto", "Crypto AI inference: tokens served each day"), c("crypto", "Venice: annualized revenue milestones")],
      },
    ],
    watch: [
      "Spot volumes against derivatives: leverage rising faster than spot trading is a warning sign.",
      "Market share shifts between the largest exchanges and on-chain venues.",
      "Whether ETF and corporate buying keep pace with new supply.",
    ],
  },
  {
    slug: "stablecoins",
    explainer: [
      {
        heading: "What it is",
        text: "Stablecoins are tokens designed to hold a fixed value, almost always one US dollar. They are the cash of crypto markets and, increasingly, a way to move dollars across borders at any hour.",
      },
      {
        heading: "How it works",
        text: "An issuer creates a token when someone deposits a dollar and destroys it when they redeem. Most back their tokens with bank deposits and short-term US Treasury bills; others hold crypto collateral or use trading strategies to keep the peg.",
      },
      {
        heading: "Where value is made",
        text: "Issuers keep the interest on reserves, which makes stablecoins very profitable when rates are high. Exchanges and payment companies that distribute them increasingly negotiate a share of that income.",
      },
    ],
    valueChain: [
      {
        layer: "Issuers",
        text: "Companies that mint and redeem tokens and hold the reserves.",
        companies: [
          { name: "Tether", note: "USDT, the largest stablecoin; private" },
          { name: "Circle", ticker: "CRCL", note: "USDC and EURC" },
          { name: "Paxos", note: "Issues PYUSD and USDG for partners; private" },
          { name: "Ripple", note: "RLUSD; private" },
          { name: "Ethena", note: "USDe, backed by crypto and hedging positions" },
          { name: "Sky", note: "USDS and DAI, backed by crypto and other assets" },
        ],
        charts: [c("stablecoins", "Who issues the supply"), c("stablecoins", "The largest stablecoins")],
      },
      {
        layer: "Reserves and custody",
        text: "Banks and fund managers that hold the assets behind the tokens.",
        companies: [
          { name: "BlackRock", ticker: "BLK", note: "Manages Circle's reserve fund" },
          { name: "BNY", ticker: "BK", note: "Custodian of stablecoin reserves" },
        ],
        charts: [c("stablecoins", "How stablecoins are backed")],
      },
      {
        layer: "Networks",
        text: "The blockchains stablecoins circulate on.",
        companies: [
          { name: "Ethereum", note: "Holds the most stablecoins" },
          { name: "Tron", note: "Widely used for USDT transfers" },
          { name: "Solana", note: "Fast-growing for payments and trading" },
        ],
        charts: [c("stablecoins", "Where stablecoins live")],
      },
      {
        layer: "Distribution and payments",
        text: "Exchanges, wallets and payment companies putting stablecoins in users' hands.",
        companies: [
          { name: "Coinbase", ticker: "COIN", note: "Distributes USDC and shares in its reserve income" },
          { name: "Stripe", note: "Stablecoin payments through Bridge; private" },
          { name: "Visa", ticker: "V", note: "Stablecoin settlement for card payments" },
          { name: "PayPal", ticker: "PYPL", note: "PYUSD" },
        ],
      },
    ],
    supply: [c("stablecoins", "Stablecoins in circulation"), c("stablecoins", "Who issues the supply")],
    demand: [c("stablecoins", "Where stablecoins live"), c("macro", "Dollar stablecoins")],
    watch: [
      "Supply growth as interest rates fall and reserve income shrinks.",
      "USDT and USDC's combined share against newer issuers.",
      "Payments use outside crypto trading.",
    ],
  },
  {
    slug: "tokenization",
    explainer: [
      {
        heading: "What it is",
        text: "Tokenization puts ownership of traditional assets, such as Treasury bills, money market funds, private credit, gold and stocks, on a blockchain as tokens.",
      },
      {
        heading: "How it works",
        text: "An asset manager or platform holds the underlying asset with a custodian and issues tokens that represent it. The tokens can settle instantly, move around the clock and be used as collateral in crypto markets.",
      },
      {
        heading: "Where value is made",
        text: "Asset managers earn fees on tokenized funds, platforms earn on issuance and transfer agency, and exchanges earn on trading tokenized stocks. Today most value sits in tokenized Treasury and money market funds.",
      },
    ],
    valueChain: [
      {
        layer: "Issuers and asset managers",
        text: "Managers offering their funds and assets as tokens.",
        companies: [
          { name: "BlackRock", ticker: "BLK", note: "BUIDL tokenized money market fund" },
          { name: "Franklin Templeton", ticker: "BEN", note: "BENJI tokenized government money fund" },
          { name: "Ondo Finance", note: "Tokenized Treasuries and stocks" },
          { name: "Apollo", ticker: "APO", note: "Tokenized private credit" },
          { name: "Paxos", note: "PAX Gold; private" },
        ],
        charts: [c("tokenization", "The largest tokenized assets"), c("tokenization", "What is being tokenized")],
      },
      {
        layer: "Platforms and infrastructure",
        text: "Issuance, transfer agency and settlement systems.",
        companies: [
          { name: "Securitize", note: "Tokenization platform and transfer agent" },
          { name: "JPMorgan Kinexys", ticker: "JPM", note: "JPMorgan's blockchain payments and settlement unit" },
          { name: "Broadridge", ticker: "BR", note: "Tokenized repo platform" },
          { name: "Digital Asset", note: "Canton Network for institutions; private" },
        ],
      },
      {
        layer: "Distribution and trading",
        text: "Exchanges and brokers offering tokenized assets.",
        companies: [
          { name: "Robinhood", ticker: "HOOD", note: "Tokenized US stocks for EU customers" },
          { name: "Coinbase", ticker: "COIN", note: "Exchange and Base network" },
        ],
      },
    ],
    supply: [c("tokenization", "Tokenized assets on-chain"), c("tokenization", "What is being tokenized")],
    demand: [c("tokenization", "The largest tokenized assets"), c("stablecoins", "Stablecoins in circulation")],
    watch: [
      "Whether growth spreads beyond a few large Treasury funds.",
      "Tokenized funds accepted as collateral by exchanges and banks.",
      "Demand for tokenized Treasuries as interest rates fall.",
    ],
  },
  {
    slug: "fintech",
    explainer: [
      {
        heading: "What it is",
        text: "Fintech covers technology companies offering financial services: trading apps, digital banks, lending and the infrastructure behind them.",
      },
      {
        heading: "How it works",
        text: "Most fintechs win customers with a cheaper, faster app, then earn from trading, interest on deposits, lending and subscriptions. Brokers, banks and crypto exchanges are converging, each adding the others' products.",
      },
      {
        heading: "Where value is made",
        text: "Revenue depends heavily on trading activity and interest rates, so it swings with markets. The strongest businesses add products that earn steadily, such as deposits, subscriptions and lending.",
      },
    ],
    valueChain: [
      {
        layer: "Brokers and trading apps",
        text: "Retail and professional trading platforms.",
        companies: [
          { name: "Robinhood", ticker: "HOOD", note: "Retail broker: stocks, options, crypto, prediction markets" },
          { name: "Interactive Brokers", ticker: "IBKR", note: "Global broker for active traders" },
          { name: "Charles Schwab", ticker: "SCHW", note: "The largest US retail broker" },
          { name: "eToro", ticker: "ETOR", note: "Social trading platform" },
        ],
        charts: [c("fintech", "Who attracted more new money?"), c("fintech", "How much does Robinhood earn from trading?"), c("fintech", "Where did trading pick up?"), c("fintech", "Revenue growth: brokers and crypto exchanges")],
      },
      {
        layer: "Digital banks",
        text: "Banks built as apps.",
        companies: [
          { name: "Nubank", ticker: "NU", note: "Latin America's largest digital bank" },
          { name: "SoFi", ticker: "SOFI", note: "US digital bank and lender" },
          { name: "Chime", ticker: "CHYM", note: "US digital banking app" },
          { name: "Revolut", note: "UK-based financial super-app; private" },
        ],
        charts: [c("fintech", "Financial super app tracker")],
      },
      {
        layer: "Crypto exchanges",
        text: "Exchanges adding stocks and other products.",
        companies: [
          { name: "Coinbase", ticker: "COIN", note: "Largest US crypto exchange" },
          { name: "Kraken", note: "Crypto exchange adding tokenized stocks" },
        ],
        charts: [c("fintech", "Was the crypto slowdown specific to the app?")],
      },
      {
        layer: "Infrastructure",
        text: "The services other fintechs build on.",
        companies: [
          { name: "Plaid", note: "Connects apps to bank accounts; private" },
          { name: "Stripe", note: "Payments and financial infrastructure; private" },
        ],
      },
    ],
    watch: [
      "Trading revenue against steadier income such as interest and subscriptions.",
      "Growth in prediction markets and event contracts.",
      "Brokers, banks and crypto exchanges moving into each other's products.",
    ],
  },
  {
    slug: "payments",
    explainer: [
      {
        heading: "What it is",
        text: "Payments is the business of moving money between buyers and sellers: card networks, the companies that process payments for merchants, wallets, buy now pay later and cross-border transfers.",
      },
      {
        heading: "How it works",
        text: "A card payment passes from the merchant's processor through a network such as Visa or Mastercard to the customer's bank, and each party takes a small fee. Newer rails such as instant bank payments and stablecoins cut out some steps.",
      },
      {
        heading: "Where value is made",
        text: "Revenue is volume multiplied by the take rate, the share of each dollar a company keeps. Networks have the highest margins; processors compete hard on price, so their take rates tend to fall as volumes grow.",
      },
    ],
    valueChain: [
      {
        layer: "Card networks",
        text: "The rails that connect banks and merchants.",
        companies: [
          { name: "Visa", ticker: "V", note: "The largest card network" },
          { name: "Mastercard", ticker: "MA", note: "Second-largest card network" },
          { name: "American Express", ticker: "AXP", note: "Network and card issuer" },
        ],
      },
      {
        layer: "Processors and acquirers",
        text: "Companies that accept payments for merchants.",
        companies: [
          { name: "Adyen", ticker: "ADYEN.AS", note: "Global payments platform for large merchants" },
          { name: "Stripe", note: "Online payments; private" },
          { name: "Fiserv", note: "Clover and bank processing" },
          { name: "Block", ticker: "XYZ", note: "Square for merchants and Cash App" },
          { name: "PayPal", ticker: "PYPL", note: "Wallet, Venmo and Braintree processing" },
        ],
        charts: [c("payments", "Payment volume by company"), c("payments", "Take rates: revenue per dollar processed")],
      },
      {
        layer: "Buy now, pay later",
        text: "Lending at checkout.",
        companies: [
          { name: "Affirm", ticker: "AFRM", note: "Instalment loans at checkout" },
          { name: "Klarna", ticker: "KLAR", note: "Buy now, pay later and shopping app" },
        ],
      },
      {
        layer: "Cross-border",
        text: "International transfers and remittances.",
        companies: [
          { name: "Wise", note: "International money transfers" },
          { name: "Remitly", ticker: "RELY", note: "Remittances" },
          { name: "Circle", ticker: "CRCL", note: "USDC for cross-border settlement" },
        ],
      },
    ],
    watch: [
      "Take rates: falling rates with rising volume show price competition.",
      "Stablecoin and instant bank payments against card volumes.",
      "Credit quality at buy now, pay later lenders.",
    ],
  },
  {
    slug: "cybersecurity",
    explainer: [
      {
        heading: "What it is",
        text: "Cybersecurity protects computers, networks and data from attack: malware, ransomware, stolen credentials and attacks on the services companies depend on.",
      },
      {
        heading: "How it works",
        text: "Companies buy layers of protection for devices, networks, cloud systems and user identities, plus monitoring to spot and respond to attacks. AI is changing both sides, helping attackers scale and defenders sift alerts.",
      },
      {
        heading: "Where value is made",
        text: "Spending is driven by incidents and regulation. Large platforms that cover several layers are taking share from single-product vendors.",
      },
    ],
    valueChain: [
      {
        layer: "Endpoint and platforms",
        text: "Protection for devices, and platforms spanning several layers.",
        companies: [
          { name: "CrowdStrike", ticker: "CRWD", note: "Endpoint protection and security platform" },
          { name: "Palo Alto Networks", ticker: "PANW", note: "Network, cloud and security operations platform" },
          { name: "Microsoft", ticker: "MSFT", note: "Security built into Windows, Azure and Microsoft 365" },
          { name: "SentinelOne", ticker: "S", note: "Endpoint protection" },
        ],
      },
      {
        layer: "Network and cloud",
        text: "Protecting traffic, websites and cloud systems.",
        companies: [
          { name: "Zscaler", ticker: "ZS", note: "Cloud-delivered network security" },
          { name: "Fortinet", ticker: "FTNT", note: "Firewalls and network security" },
          { name: "Cloudflare", ticker: "NET", note: "Web security and DDoS protection" },
        ],
      },
      {
        layer: "Identity",
        text: "Controlling who can access what.",
        companies: [
          { name: "Okta", ticker: "OKTA", note: "Identity and login management" },
          { name: "SailPoint", ticker: "SAIL", note: "Identity governance" },
        ],
      },
      {
        layer: "Financial sector",
        text: "Where attacks hit banks, exchanges and payments.",
        companies: [{ name: "Chainalysis", note: "Blockchain investigations and crypto crime data; private" }],
        charts: [c("cybersecurity", "Cyber incidents at banks")],
      },
    ],
    watch: [
      "Cyber incidents at banks and whether they cause outages for customers.",
      "Preparation for quantum computers breaking today's encryption.",
      "Consolidation as platforms buy single-product vendors.",
    ],
  },
  {
    slug: "quantum-computing",
    explainer: [
      {
        heading: "What it is",
        text: "Quantum computers use qubits, which can hold combinations of 0 and 1 at once, to solve certain problems that ordinary computers cannot handle in practice, such as simulating molecules or breaking some kinds of encryption.",
      },
      {
        heading: "How it works",
        text: "Qubits are fragile, so today's machines make many errors. The race is to build enough reliable, error-corrected qubits to run useful programs, using competing approaches: superconducting circuits, trapped ions, neutral atoms and photons.",
      },
      {
        heading: "Why it matters",
        text: "A large enough machine could break the public-key encryption that secures the internet, banking and crypto. That is why governments are moving systems to post-quantum cryptography, with NIST publishing standards in 2024.",
      },
    ],
    valueChain: [
      {
        layer: "Hardware",
        text: "Companies building quantum processors.",
        charts: [c("quantum-computing", "Quantum hardware milestones"), c("quantum-computing", "Quarterly revenue"), c("quantum-computing", "Contracted work")],
        companies: [
          { name: "IBM", ticker: "IBM", note: "Superconducting processors and a public roadmap to error correction" },
          { name: "Google Quantum AI", ticker: "GOOGL", note: "Superconducting chips, part of Alphabet" },
          { name: "IonQ", ticker: "IONQ", note: "Trapped-ion computers" },
          { name: "Quantinuum", note: "Trapped-ion computers, majority owned by Honeywell" },
          { name: "Rigetti", ticker: "RGTI", note: "Superconducting processors" },
          { name: "D-Wave", ticker: "QBTS", note: "Quantum annealing systems" },
          { name: "Quantum Computing Inc.", ticker: "QUBT", note: "Photonics and advanced packaging" },
          { name: "QuEra", note: "Neutral-atom processors" },
          { name: "Xanadu", note: "Photonic processors" },
          { name: "PsiQuantum", note: "Photonic quantum computers; private" },
        ],
      },
      {
        layer: "Cloud access and software",
        text: "Running programs on quantum hardware.",
        charts: [c("quantum-computing", "D-Wave cloud adoption")],
        companies: [
          { name: "Amazon", ticker: "AMZN", note: "Amazon Braket quantum cloud" },
          { name: "Microsoft", ticker: "MSFT", note: "Azure Quantum and its own qubit research" },
        ],
      },
      {
        layer: "Post-quantum security",
        text: "Moving encryption to algorithms quantum computers cannot break.",
        companies: [{ name: "PQShield", note: "Post-quantum cryptography; private" }],
      },
    ],
    watch: [
      "Error-corrected (logical) qubit counts against company roadmaps.",
      "How much cloud revenue comes from applications customers use in production.",
      "How bitcoin, Ethereum and banks plan to upgrade their cryptography.",
    ],
  },
  {
    slug: "space-economy",
    explainer: [
      {
        heading: "What it is",
        text: "The space economy covers launching rockets, building satellites and selling what they provide: internet access, Earth images and data, navigation and services to governments.",
      },
      {
        heading: "How it works",
        text: "Reusable rockets have cut launch costs sharply, making it possible to put up constellations of thousands of small satellites in low Earth orbit. Governments remain the largest customers, especially for defence.",
      },
      {
        heading: "Where value is made",
        text: "Most revenue comes from services delivered from orbit, above all satellite internet, not from launch itself. Whoever controls cheap launch has an advantage in building constellations.",
      },
    ],
    valueChain: [
      {
        layer: "Launch",
        text: "Getting payloads to orbit.",
        charts: [c("space-economy", "Who uses Falcon?"), c("space-economy", "SpaceX launch activity")],
        companies: [
          { name: "SpaceX", ticker: "SPCX", note: "Falcon, Starship and the Starlink network" },
          { name: "Rocket Lab", ticker: "RKLB", note: "Electron and Neutron rockets and spacecraft" },
          { name: "Blue Origin", note: "New Glenn rocket; private" },
        ],
      },
      {
        layer: "Satellites and manufacturing",
        text: "Building spacecraft.",
        charts: [c("space-economy", "Rocket Lab order book")],
        companies: [
          { name: "Rocket Lab", ticker: "RKLB", note: "Spacecraft and satellite components" },
          { name: "Airbus", ticker: "AIR.PA", note: "Satellites and space systems" },
          { name: "Lockheed Martin", ticker: "LMT", note: "Military and government spacecraft" },
        ],
      },
      {
        layer: "Connectivity",
        text: "Internet and phone service from orbit.",
        charts: [c("space-economy", "Starlink subscriptions"), c("space-economy", "Iridium connected devices")],
        companies: [
          { name: "Iridium", ticker: "IRDM", note: "Satellite voice, broadband and connected devices" },
          { name: "Starlink", note: "SpaceX's satellite internet, the largest constellation" },
          { name: "AST SpaceMobile", ticker: "ASTS", note: "Satellite service direct to ordinary phones" },
          { name: "Eutelsat", ticker: "ETL.PA", note: "OneWeb low-orbit internet" },
        ],
      },
      {
        layer: "Earth observation",
        text: "Images and data from orbit.",
        charts: [c("space-economy", "Planet contracted work"), c("space-economy", "Recurring contract value")],
        companies: [{ name: "Planet Labs", ticker: "PL", note: "Daily satellite images of the Earth" }],
      },
    ],
    watch: [
      "Launch cadence and Starship progress.",
      "Satellite internet subscribers and revenue.",
      "Government and defence space budgets.",
    ],
  },
  {
    slug: "biotech",
    explainer: [
      {
        heading: "What it is",
        text: "Biotech develops medicines from biology: antibodies, gene and cell therapies, RNA drugs and the tools used to discover them.",
      },
      {
        heading: "How it works",
        text: "A drug moves from discovery through three phases of clinical trials to approval by regulators such as the FDA, a process that usually takes a decade or more and fails most of the time. AI is being used to find and design candidates faster.",
      },
      {
        heading: "Where value is made",
        text: "Value is created at approval and captured over the patent life of a successful drug. Large pharma companies often buy biotechs once their drugs show results, and funding for young biotechs rises and falls with interest rates.",
      },
    ],
    valueChain: [
      {
        layer: "Discovery and AI",
        text: "Finding and designing drug candidates.",
        companies: [
          { name: "Recursion", ticker: "RXRX", note: "AI-driven drug discovery" },
          { name: "Isomorphic Labs", note: "AI drug design, part of Alphabet" },
          { name: "Schrödinger", ticker: "SDGR", note: "Software for molecular simulation" },
          { name: "Insilico Medicine", note: "AI-designed drugs in clinical trials" },
          { name: "Benchling", note: "Lab software used to record experiments (private)" },
        ],
      },
      {
        layer: "Drug developers",
        text: "Biotechs taking drugs through trials to market.",
        companies: [
          { name: "Vertex", ticker: "VRTX", note: "Cystic fibrosis and gene-editing medicines" },
          { name: "Regeneron", ticker: "REGN", note: "Antibody medicines" },
          { name: "Alnylam", ticker: "ALNY", note: "RNA interference medicines" },
          { name: "Moderna", ticker: "MRNA", note: "mRNA vaccines and medicines" },
        ],
      },
      {
        layer: "Large pharma",
        text: "Companies with the largest sales, often buyers of biotechs.",
        companies: [
          { name: "Eli Lilly", ticker: "LLY", note: "Obesity and diabetes medicines" },
          { name: "Novo Nordisk", ticker: "NVO", note: "Obesity and diabetes medicines" },
        ],
      },
      {
        layer: "Tools and manufacturing",
        text: "Equipment, sequencing and contract manufacturing.",
        companies: [
          { name: "Thermo Fisher", ticker: "TMO", note: "Lab equipment and contract manufacturing" },
          { name: "Illumina", ticker: "ILMN", note: "DNA sequencing" },
          { name: "Lonza", ticker: "LONN.SW", note: "Contract drug manufacturing" },
        ],
      },
      {
        layer: "Medical devices",
        text: "Devices that treat patients directly, from surgical robots to energy-based treatments.",
        companies: [
          { name: "Pulse Biosciences", ticker: "PLSE", note: "Ultrashort electrical pulses to treat thyroid nodules and heart rhythm problems; early sales" },
          { name: "Intuitive Surgical", ticker: "ISRG", note: "da Vinci surgical robots" },
        ],
      },
      {
        layer: "Decentralised science (DeSci)",
        text: "Crypto networks that fund research and put its results on chain.",
        companies: [
          { name: "BIO Protocol", note: "Launches and funds research DAOs (bioDAOs)" },
          { name: "VitaDAO", note: "Funds longevity research; Pfizer invested in 2023" },
          { name: "ResearchHub", note: "Pays researchers for peer review and open research" },
          { name: "Molecule", note: "Puts research intellectual property on chain (IP-NFTs)" },
        ],
      },
    ],
    watch: [
      "FDA approvals and late-stage trial results.",
      "Biotech funding and acquisitions by large pharma.",
      "Whether AI-designed drugs succeed in clinical trials.",
      "The patent cliff: which big drugs lose protection, and who buys to replace them.",
      "Whether DeSci money reaches research, and whether any of it is licensed to a drug maker.",
    ],
  },
  {
    slug: "energy",
    explainer: [
      {
        heading: "What it is",
        text: "Energy covers how power is generated, moved and stored: oil and gas, nuclear, renewables, the grid and batteries.",
      },
      {
        heading: "How it works",
        text: "Power stations feed electricity into grids that balance supply and demand every second. Demand had been flat for years in rich countries and is now rising again with data centres, electric vehicles and factories.",
      },
      {
        heading: "Where value is made",
        text: "Shortages of grid connections, transformers and firm power are pushing value towards companies that can supply reliable electricity quickly, such as nuclear and gas plant owners, and towards grid equipment makers.",
      },
    ],
    valueChain: [
      {
        layer: "Generation",
        text: "Power plants and their owners.",
        companies: [
          { name: "NextEra Energy", ticker: "NEE", note: "Largest US renewable generator" },
          { name: "Constellation Energy", ticker: "CEG", note: "Largest US nuclear fleet" },
          { name: "Vistra", ticker: "VST", note: "Gas and nuclear power" },
        ],
        charts: [c("energy", "Turbine orders and sales"), c("energy", "Nuclear generation and utilisation"), c("ai", "Energy needed for AI")],
      },
      {
        layer: "Fuels",
        text: "Oil, gas and uranium.",
        charts: [c("energy", "Uranium production and sales")],
        companies: [
          { name: "ExxonMobil", ticker: "XOM", note: "Oil and gas" },
          { name: "Chevron", ticker: "CVX", note: "Oil and gas" },
          { name: "Cameco", ticker: "CCJ", note: "Uranium" },
        ],
      },
      {
        layer: "Grid equipment",
        text: "Turbines, transformers and electrical gear.",
        charts: [c("energy", "Grid equipment demand")],
        companies: [
          { name: "GE Vernova", ticker: "GEV", note: "Gas turbines, wind and grid equipment" },
          { name: "Siemens Energy", ticker: "ENR.DE", note: "Turbines and grid technology" },
          { name: "Eaton", ticker: "ETN", note: "Electrical equipment for grids and data centres" },
        ],
      },
      {
        layer: "Data centre operators",
        text: "Large buyers of electricity through long-term power contracts.",
        charts: [c("energy", "Metered data centre demand"), c("energy", "Nuclear power agreements")],
        companies: [
          { name: "Microsoft", ticker: "MSFT", note: "Crane restart agreement" },
          { name: "Meta", ticker: "META", note: "Clinton power purchase agreement" },
          { name: "Amazon", ticker: "AMZN", note: "Calvert Cliffs expansion" },
          { name: "Alphabet", ticker: "GOOGL", note: "Google’s nuclear capacity agreement with Constellation" },
        ],
      },
      {
        layer: "Storage and new nuclear",
        text: "Batteries, small reactors and next-generation geothermal.",
        charts: [c("energy", "Battery storage deployments"), c("energy", "Megapack factory capacity")],
        companies: [
          { name: "Tesla", ticker: "TSLA", note: "Megapack for utility storage and Powerwall for homes" },
          { name: "Fluence", ticker: "FLNC", note: "Grid battery storage" },
          { name: "CATL", ticker: "300750.SZ", note: "The largest battery maker" },
          { name: "Oklo", ticker: "OKLO", note: "Small nuclear reactors in development" },
          { name: "X-energy", ticker: "XE", note: "Small modular reactors and their own TRISO fuel; Amazon is an investor" },
          { name: "Fervo Energy", ticker: "FRVO", note: "Enhanced geothermal power plants, running day and night" },
        ],
      },
    ],
    watch: [
      "Electricity demand from data centres against new generation and grid capacity.",
      "Power purchase deals between tech companies and nuclear or gas generators.",
      "Lead times for transformers and turbines.",
    ],
  },
];

export const contentFor = (slug: string) => sectorContent.find((s) => s.slug === slug);
