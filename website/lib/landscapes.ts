// Industry landscapes: who is building each sector, in groups. Names only (no logos: those are
// the companies' trademarks). A ticker is given only for a company's own listing, so the name
// links to its profile where there is one. A selection, not every company; some fit more than
// one group, and a company appears once per landscape unless it plainly leads two groups.

export type LandscapeCompany = { name: string; ticker?: string };
export type LandscapeGroup = { name: string; companies: LandscapeCompany[] };
export type Landscape = { slug: string; subject: string; groups: LandscapeGroup[] };

const co = (name: string, ticker?: string): LandscapeCompany => (ticker ? { name, ticker } : { name });
const group = (name: string, ...companies: LandscapeCompany[]): LandscapeGroup => ({ name, companies });

export const LANDSCAPE_AS_OF = "January 2027";

export const landscapes: Landscape[] = [
  {
    slug: "ai",
    subject: "AI",
    groups: [
      group("Frontier model labs", co("OpenAI"), co("Anthropic", "ANT"), co("Google DeepMind"), co("Meta", "META"), co("xAI (SpaceX)"), co("Mistral AI"), co("DeepSeek"), co("Moonshot AI"), co("Alibaba Qwen")),
      group("Open-weight and specialist models", co("Cohere"), co("AI21 Labs"), co("Reka"), co("Black Forest Labs"), co("Stability AI"), co("Midjourney"), co("ElevenLabs")),
      group("AI chips", co("NVIDIA", "NVDA"), co("AMD", "AMD"), co("Broadcom", "AVGO"), co("Marvell", "MRVL"), co("Intel", "INTC"), co("Cerebras", "CBRS"), co("Groq"), co("Tenstorrent")),
      group("Foundries, memory and equipment", co("TSMC", "TSM"), co("SK Hynix"), co("Samsung Electronics"), co("Micron", "MU"), co("ASML", "ASML"), co("Applied Materials", "AMAT"), co("Lam Research", "LRCX"), co("SanDisk", "SNDK")),
      group("Hyperscale clouds", co("Microsoft", "MSFT"), co("Amazon", "AMZN"), co("Alphabet", "GOOGL"), co("Oracle", "ORCL"), co("Alibaba Cloud")),
      group("GPU clouds", co("CoreWeave", "CRWV"), co("Nebius", "NBIS"), co("IREN", "IREN"), co("Lambda"), co("Crusoe"), co("Together AI"), co("Vultr")),
      group("Data centres, power and cooling", co("Equinix", "EQIX"), co("Digital Realty", "DLR"), co("Vertiv", "VRT"), co("Schneider Electric"), co("Eaton", "ETN"), co("Applied Digital", "APLD"), co("TeraWulf", "WULF"), co("Hut 8", "HUT")),
      group("Networking", co("Arista Networks", "ANET"), co("Cisco", "CSCO"), co("Celestica", "CLS"), co("Coherent", "COHR"), co("Credo", "CRDO"), co("Lumentum (agreed sale to Marvell)", "LITE")),
      group("Data and developer tools", co("Databricks"), co("Snowflake", "SNOW"), co("Scale AI"), co("Hugging Face"), co("Pinecone"), co("LangChain"), co("Weights & Biases (CoreWeave)")),
      group("AI applications and agents", co("Cursor (Anysphere)"), co("Perplexity"), co("Harvey"), co("Glean"), co("Sierra"), co("Cognition"), co("Palantir", "PLTR"), co("ServiceNow", "NOW")),
      group("Decentralised compute and AI networks", co("Bittensor"), co("io.net"), co("Akash Network"), co("Render Network"), co("Gensyn"), co("Aethir")),
    ],
  },
  {
    slug: "robotics",
    subject: "physical AI and robotics",
    groups: [
      group("Humanoids and home robots", co("Figure"), co("Tesla Optimus"), co("1X"), co("Apptronik"), co("Agility Robotics", "AGLT"), co("Boston Dynamics"), co("NEURA Robotics"), co("Unitree"), co("AGIBOT"), co("UBTech"), co("XPeng Robotics"), co("Galbot"), co("Humanoid"), co("Sunday"), co("The Bot Company")),
      group("Robot AI models", co("Physical Intelligence"), co("Skild AI"), co("Generalist"), co("Genesis AI"), co("Google DeepMind"), co("NVIDIA GR00T")),
      group("General AI models now running robots", co("OpenAI"), co("Anthropic", "ANT")),
      group("Simulation, testing and dev tools", co("NVIDIA Isaac"), co("MuJoCo"), co("Applied Intuition"), co("World Labs"), co("Moonlake AI"), co("Lightwheel"), co("Antioch"), co("Rumio"), co("Robocurve"), co("Foxglove"), co("Viam"), co("Formant")),
      group("Training data and teleoperation", co("Scale AI"), co("XDOF"), co("Mecka"), co("microagi"), co("Micro1"), co("Encord")),
      group("Factories, warehouses and services", co("Mind Robotics"), co("Agile Robots"), co("Dyna Robotics"), co("Eka"), co("Rhoda AI"), co("Tutor Intelligence"), co("Locus Robotics"), co("Symbotic", "SYM"), co("Formic"), co("FANUC"), co("ABB"), co("KUKA"), co("Yaskawa"), co("Watney")),
      group("Construction, mining, food and farms", co("Bedrock Robotics"), co("Atoms"), co("Field AI"), co("Carbon Robotics"), co("John Deere", "DE"), co("Bonsai Robotics")),
      group("Self-driving and delivery", co("Waymo"), co("Aurora Innovation", "AUR"), co("Zoox"), co("Wayve"), co("Pony.ai", "PONY"), co("Baidu Apollo Go"), co("Zipline")),
      group("Defence", co("Anduril"), co("Shield AI"), co("Saronic"), co("Helsing"), co("Quantum Systems"), co("Tekever")),
      group("Joints, hands, sensors and chips", co("Harmonic Drive Systems"), co("Nabtesco"), co("Sanhua"), co("Tuopu"), co("Hesai", "HSAI"), co("RoboSense"), co("PaXini"), co("LinkerBot"), co("NVIDIA", "NVDA"), co("Qualcomm", "QCOM"), co("Horizon Robotics")),
      group("Schools and hobbyists", co("FF EAI Robotics (FFR)"), co("Pollen Robotics"), co("Booster Robotics")),
    ],
  },
  {
    slug: "crypto",
    subject: "crypto",
    groups: [
      group("Base layers", co("Bitcoin"), co("Ethereum"), co("Solana"), co("BNB Chain"), co("Avalanche"), co("Tron"), co("Sui"), co("Aptos"), co("Hyperliquid")),
      group("Ethereum scaling (layer 2s)", co("Arbitrum"), co("Base"), co("Optimism"), co("zkSync"), co("Starknet"), co("Polygon")),
      group("Exchanges", co("Binance"), co("Coinbase", "COIN"), co("Kraken"), co("OKX"), co("Bybit"), co("Bullish", "BLSH"), co("Gemini", "GEMI")),
      group("DeFi", co("Uniswap"), co("Aave"), co("Lido"), co("EigenLayer"), co("Sky (Maker)"), co("Ethena"), co("Pendle"), co("Jupiter")),
      group("Derivatives and prediction markets", co("Hyperliquid"), co("Deribit (Coinbase)"), co("CME Group", "CME"), co("dYdX"), co("Polymarket"), co("Kalshi")),
      group("Custody and institutional infrastructure", co("BitGo"), co("Anchorage Digital"), co("Fireblocks"), co("Copper"), co("Ripple")),
      group("Funds and asset managers", co("BlackRock (iShares)", "BLK"), co("Fidelity Digital Assets"), co("Grayscale"), co("Bitwise"), co("21Shares"), co("Galaxy Digital", "GLXY")),
      group("Bitcoin treasury companies", co("Strategy", "MSTR"), co("MARA Holdings", "MARA"), co("Metaplanet"), co("Twenty One Capital"), co("Bitmine Immersion", "BMNR")),
      group("Miners", co("MARA Holdings", "MARA"), co("Riot Platforms", "RIOT"), co("CleanSpark", "CLSK"), co("Cipher Mining", "CIFR"), co("IREN", "IREN"), co("Core Scientific", "CORZ"), co("TeraWulf", "WULF"), co("Hut 8", "HUT")),
      group("Wallets and infrastructure", co("MetaMask (Consensys)"), co("Phantom"), co("Ledger"), co("Chainlink"), co("Alchemy"), co("Circle Internet", "CRCL")),
      group("DePIN", co("Helium"), co("Render Network"), co("Filecoin"), co("GEODNET"), co("Grass"), co("Hivemapper"), co("io.net")),
    ],
  },
  {
    slug: "stablecoins",
    subject: "stablecoins",
    groups: [
      group("Dollar stablecoin issuers", co("Tether (USDT)"), co("Circle (USDC)", "CRCL"), co("Paxos"), co("PayPal (PYUSD)", "PYPL"), co("Ripple (RLUSD)"), co("First Digital"), co("World Liberty (USD1)")),
      group("Synthetic and crypto-backed dollars", co("Sky (USDS, DAI)"), co("Ethena (USDe)"), co("Frax"), co("Liquity")),
      group("Euro and other currencies", co("Circle (EURC)"), co("Société Générale-FORGE"), co("Monerium"), co("StablR"), co("Schuman Financial")),
      group("Bank-issued and tokenised deposits", co("JPMorgan Kinexys", "JPM"), co("Citi Token Services", "C"), co("HSBC"), co("BNY", "BK")),
      group("Reserve managers and custodians", co("BlackRock", "BLK"), co("BNY", "BK"), co("Cantor Fitzgerald"), co("State Street", "STT")),
      group("Stablecoin infrastructure and APIs", co("Bridge (Stripe)"), co("BVNK"), co("Brale"), co("Agora"), co("M^0"), co("Zerohash")),
      group("Payments networks using stablecoins", co("Visa", "V"), co("Mastercard", "MA"), co("Stripe"), co("PayPal", "PYPL"), co("Worldpay (Global Payments)")),
      group("Chains built for stablecoins", co("Tron"), co("Ethereum"), co("Solana"), co("Plasma"), co("Stable"), co("Arc (Circle)"), co("Tempo (Stripe)")),
      group("On and off ramps", co("MoonPay"), co("Coinbase", "COIN"), co("Kraken"), co("Transak"), co("Yellow Card")),
    ],
  },
  {
    slug: "tokenization",
    subject: "tokenisation",
    groups: [
      group("Tokenised Treasury and money funds", co("BlackRock BUIDL", "BLK"), co("Franklin Templeton BENJI", "BEN"), co("Ondo Finance"), co("WisdomTree", "WT"), co("Superstate"), co("Fidelity")),
      group("Tokenisation platforms", co("Securitize"), co("Ondo Finance"), co("Centrifuge"), co("Tokeny (Apex Group)"), co("Libre"), co("Midas")),
      group("Tokenised stocks", co("Robinhood", "HOOD"), co("Kraken xStocks"), co("Dinari"), co("Ondo Global Markets")),
      group("Private credit and real-world assets", co("Figure Technology", "FIGR"), co("Maple Finance"), co("Goldfinch"), co("Centrifuge"), co("Apollo", "APO")),
      group("Bank and market-infrastructure platforms", co("JPMorgan Kinexys", "JPM"), co("Broadridge DLR", "BR"), co("DTCC"), co("Euroclear"), co("HSBC Orion"), co("Canton Network")),
      group("Chains used for tokenised assets", co("Ethereum"), co("Polygon"), co("Solana"), co("Avalanche"), co("Stellar"), co("Canton"), co("Provenance")),
      group("Regulated exchanges and transfer agents", co("tZERO"), co("SIX Digital Exchange"), co("Archax"), co("Nasdaq", "NDAQ")),
      group("Oracles and data", co("Chainlink"), co("RWA.xyz"), co("Pyth Network"), co("Chronicle")),
      group("Custody", co("BNY", "BK"), co("Anchorage Digital"), co("Coinbase Custody", "COIN"), co("Fireblocks"), co("Zodia Custody")),
    ],
  },
  {
    slug: "fintech",
    subject: "fintech",
    groups: [
      group("Neobanks", co("Nubank", "NU"), co("Revolut"), co("Chime", "CHYM"), co("Monzo"), co("SoFi", "SOFI"), co("Wise"), co("Starling")),
      group("Brokers and trading apps", co("Robinhood", "HOOD"), co("Interactive Brokers", "IBKR"), co("eToro", "ETOR"), co("Webull", "BULL"), co("Public"), co("Trading 212")),
      group("Crypto-first super apps", co("Coinbase", "COIN"), co("Kraken"), co("Binance"), co("Bybit"), co("OKX")),
      group("Buy now, pay later", co("Klarna", "KLAR"), co("Affirm", "AFRM"), co("Afterpay (Block)"), co("Zip")),
      group("Lending and credit", co("Upstart", "UPST"), co("LendingClub", "LC"), co("Pagaya", "PGY"), co("Figure Technology", "FIGR")),
      group("Wealth and savings", co("Betterment"), co("Wealthfront"), co("Acorns"), co("Moneybox"), co("Stash")),
      group("Banking-as-a-service and core banking", co("Thought Machine"), co("Mambu"), co("Unit"), co("Synctera"), co("Temenos"), co("nCino", "NCNO")),
      group("Business finance", co("Brex"), co("Ramp"), co("Mercury"), co("Bill.com", "BILL"), co("Tide")),
      group("Data, identity and fraud", co("Plaid"), co("Experian"), co("Alloy"), co("Socure"), co("Persona"), co("Onfido (Entrust)")),
      group("Emerging-market super apps", co("Grab", "GRAB"), co("Sea (SeaMoney)", "SE"), co("Mercado Pago (MercadoLibre)", "MELI"), co("Paytm"), co("M-Pesa (Safaricom)")),
    ],
  },
  {
    slug: "payments",
    subject: "payments",
    groups: [
      group("Card networks", co("Visa", "V"), co("Mastercard", "MA"), co("American Express", "AXP"), co("UnionPay"), co("Discover (Capital One)", "COF")),
      group("Merchant acquirers and processors", co("Fiserv"), co("Global Payments (Worldpay)", "GPN"), co("Nexi"), co("Worldline"), co("Elavon (U.S. Bank)")),
      group("Online payment platforms", co("Stripe"), co("Adyen"), co("PayPal", "PYPL"), co("Checkout.com"), co("Block", "XYZ"), co("Shopify Payments", "SHOP")),
      group("Wallets", co("Apple Pay", "AAPL"), co("Google Pay"), co("Alipay (Ant Group)"), co("WeChat Pay (Tencent)"), co("Paytm")),
      group("Real-time and account-to-account", co("Pix (Banco Central do Brasil)"), co("UPI (NPCI)"), co("FedNow"), co("Zelle (Early Warning)"), co("Open banking: TrueLayer, Tink")),
      group("Cross-border and remittance", co("Wise"), co("Remitly", "RELY"), co("Western Union", "WU"), co("Ripple"), co("Airwallex"), co("dLocal", "DLO")),
      group("Card issuing and processing", co("Marqeta", "MQ"), co("Lithic"), co("Galileo (SoFi)"), co("Highnote"), co("Thredd")),
      group("Business payments and AP", co("Bill.com", "BILL"), co("AvidXchange"), co("Corpay", "CPAY"), co("Flywire", "FLYW"), co("Payoneer", "PAYO")),
      group("Stablecoin and crypto payments", co("Circle", "CRCL"), co("Bridge (Stripe)"), co("BVNK"), co("BitPay"), co("Coinbase Payments", "COIN")),
      group("Fraud, risk and tokens", co("Forter"), co("Riskified", "RSKD"), co("Sift"), co("Featurespace (Visa)"), co("Sardine")),
    ],
  },
  {
    slug: "quantum-computing",
    subject: "quantum computing",
    groups: [
      group("Superconducting qubits", co("IBM", "IBM"), co("Google Quantum AI"), co("Rigetti", "RGTI"), co("IQM"), co("Alice & Bob"), co("Anyon Systems")),
      group("Trapped ions", co("IonQ", "IONQ"), co("Quantinuum"), co("AQT"), co("eleQtron")),
      group("Neutral atoms", co("QuEra"), co("Pasqal"), co("Atom Computing"), co("Infleqtion"), co("planqc")),
      group("Photonics", co("PsiQuantum"), co("Xanadu"), co("Quandela"), co("ORCA Computing"), co("QuiX Quantum")),
      group("Spin, topological and other qubits", co("Microsoft Quantum", "MSFT"), co("Intel", "INTC"), co("Diraq"), co("Quantum Motion"), co("Silicon Quantum Computing")),
      group("Quantum annealing", co("D-Wave", "QBTS")),
      group("Cloud access", co("Amazon Braket", "AMZN"), co("Azure Quantum", "MSFT"), co("IBM Quantum Platform", "IBM"), co("qBraid")),
      group("Software and algorithms", co("Classiq"), co("Q-CTRL"), co("Phasecraft"), co("Riverlane"), co("NVIDIA CUDA-Q", "NVDA")),
      group("Components and cryogenics", co("Bluefors"), co("Oxford Instruments"), co("Quantum Machines"), co("Zurich Instruments"), co("Qblox")),
      group("Post-quantum security and sensing", co("PQShield"), co("SandboxAQ"), co("ID Quantique"), co("Quantum Computing Inc.", "QUBT"), co("Q-CTRL")),
    ],
  },
  {
    slug: "cybersecurity",
    subject: "cybersecurity",
    groups: [
      group("Network security and firewalls", co("Palo Alto Networks", "PANW"), co("Fortinet", "FTNT"), co("Check Point", "CHKP"), co("Cisco", "CSCO"), co("Juniper (HPE)")),
      group("Endpoint and extended detection", co("CrowdStrike", "CRWD"), co("SentinelOne", "S"), co("Microsoft Defender", "MSFT"), co("Sophos"), co("Trend Micro")),
      group("Cloud security", co("Wiz (Google)"), co("Orca Security"), co("Lacework (Fortinet)"), co("Aqua Security"), co("Upwind")),
      group("Identity and access", co("Okta", "OKTA"), co("CyberArk (Palo Alto Networks)"), co("Ping Identity"), co("SailPoint", "SAIL"), co("Microsoft Entra", "MSFT")),
      group("Zero trust and secure access", co("Zscaler", "ZS"), co("Cloudflare", "NET"), co("Netskope", "NTSK"), co("Cato Networks")),
      group("Security operations and data", co("Splunk (Cisco)"), co("Google Security Operations"), co("Rapid7", "RPD"), co("Arctic Wolf"), co("Cribl")),
      group("Email and human risk", co("Proofpoint"), co("Mimecast"), co("Abnormal Security"), co("KnowBe4")),
      group("Application and code security", co("Snyk"), co("Veracode"), co("Checkmarx"), co("GitHub Advanced Security")),
      group("AI security", co("HiddenLayer"), co("Noma Security"), co("Protect AI (Palo Alto Networks)"), co("Lakera (Check Point)"), co("Prompt Security (SentinelOne)")),
      group("Threat intelligence and incident response", co("Google Mandiant"), co("Recorded Future (Mastercard)"), co("Unit 42 (Palo Alto)"), co("Kroll")),
      group("Crypto and Web3 security", co("Chainalysis"), co("TRM Labs"), co("Elliptic"), co("CertiK"), co("Trail of Bits")),
    ],
  },
  {
    slug: "space-economy",
    subject: "the space economy",
    groups: [
      group("Launch", co("SpaceX", "SPCX"), co("Rocket Lab", "RKLB"), co("Blue Origin"), co("United Launch Alliance"), co("Arianespace"), co("Firefly Aerospace", "FLY"), co("Relativity Space")),
      group("Satellite broadband", co("Starlink (SpaceX)"), co("Amazon Kuiper", "AMZN"), co("Eutelsat OneWeb"), co("SES"), co("Viasat", "VSAT")),
      group("Direct to phone", co("AST SpaceMobile", "ASTS"), co("Starlink Direct to Cell"), co("Globalstar", "GSAT"), co("Iridium", "IRDM"), co("Lynk Global")),
      group("Earth observation", co("Planet Labs", "PL"), co("Vantor (formerly Maxar)"), co("BlackSky", "BKSY"), co("ICEYE"), co("Capella Space"), co("Satellogic", "SATL")),
      group("Satellite makers and parts", co("Airbus Defence and Space"), co("Thales Alenia Space"), co("York Space Systems"), co("Apex"), co("Redwire", "RDW")),
      group("Space stations and in-space services", co("Axiom Space"), co("Vast"), co("Voyager Technologies", "VOYG"), co("Astroscale"), co("Varda Space")),
      group("Moon and deep space", co("Intuitive Machines", "LUNR"), co("Firefly Aerospace", "FLY"), co("ispace"), co("Astrobotic")),
      group("Ground stations and data", co("KSAT"), co("AWS Ground Station", "AMZN"), co("Spire Global", "SPIR"), co("HawkEye 360")),
      group("Electric aircraft and air mobility", co("BETA Technologies", "BETA"), co("Joby Aviation", "JOBY"), co("Archer Aviation", "ACHR")),
      group("Defence space", co("Lockheed Martin", "LMT"), co("Northrop Grumman", "NOC"), co("L3Harris", "LHX"), co("Anduril"), co("True Anomaly")),
    ],
  },
  {
    slug: "biotech",
    subject: "biotech",
    groups: [
      group("Large pharma", co("Eli Lilly", "LLY"), co("Novo Nordisk", "NVO"), co("Johnson & Johnson", "JNJ"), co("Merck", "MRK"), co("Pfizer", "PFE"), co("AbbVie", "ABBV"), co("AstraZeneca", "AZN"), co("Roche")),
      group("Large biotech", co("Amgen", "AMGN"), co("Gilead", "GILD"), co("Regeneron", "REGN"), co("Vertex", "VRTX"), co("Biogen", "BIIB")),
      group("AI drug discovery", co("Recursion", "RXRX"), co("Isomorphic Labs"), co("Insilico Medicine"), co("Xaira Therapeutics"), co("Iambic Therapeutics"), co("Generate Biomedicines")),
      group("Gene editing and gene therapy", co("CRISPR Therapeutics", "CRSP"), co("Intellia", "NTLA"), co("Beam Therapeutics", "BEAM"), co("Prime Medicine", "PRME"), co("Sarepta", "SRPT")),
      group("Cell therapy", co("Kite (Gilead)"), co("Legend Biotech", "LEGN"), co("Arcellx", "ACLX"), co("Allogene", "ALLO")),
      group("RNA medicines and vaccines", co("Moderna", "MRNA"), co("BioNTech", "BNTX"), co("Alnylam", "ALNY"), co("Ionis", "IONS"), co("Arrowhead", "ARWR")),
      group("Obesity and metabolism", co("Eli Lilly", "LLY"), co("Novo Nordisk", "NVO"), co("Viking Therapeutics", "VKTX"), co("Structure Therapeutics", "GPCR")),
      group("Tools, sequencing and lab automation", co("Thermo Fisher", "TMO"), co("Danaher", "DHR"), co("Illumina", "ILMN"), co("10x Genomics", "TXG"), co("Ginkgo Bioworks", "DNA")),
      group("Contract research and manufacturing", co("IQVIA", "IQV"), co("Lonza"), co("Samsung Biologics"), co("WuXi AppTec"), co("Catalent (Novo Holdings)")),
      group("Medical devices", co("Pulse Biosciences", "PLSE"), co("Intuitive Surgical", "ISRG"), co("Boston Scientific", "BSX"), co("Medtronic", "MDT")),
      group("DeSci", co("VitaDAO"), co("BIO Protocol"), co("Molecule"), co("ResearchHub"), co("Pump.science")),
    ],
  },
  {
    slug: "energy",
    subject: "energy",
    groups: [
      group("Oil and gas majors", co("ExxonMobil", "XOM"), co("Chevron", "CVX"), co("Shell", "SHEL"), co("BP", "BP"), co("TotalEnergies", "TTE"), co("Saudi Aramco")),
      group("Utilities", co("NextEra Energy", "NEE"), co("Duke Energy", "DUK"), co("Southern Company", "SO"), co("Dominion Energy", "D"), co("Iberdrola"), co("Enel")),
      group("Power producers selling to data centres", co("Constellation Energy", "CEG"), co("Vistra", "VST"), co("Talen Energy", "TLN"), co("NRG Energy", "NRG")),
      group("Nuclear and fuel", co("Cameco", "CCJ"), co("Centrus Energy", "LEU"), co("Westinghouse"), co("Oklo", "OKLO"), co("NuScale", "SMR"), co("Kairos Power"), co("TerraPower"), co("X-energy", "XE")),
      group("Fusion", co("Commonwealth Fusion Systems"), co("Helion"), co("TAE Technologies"), co("Tokamak Energy")),
      group("Solar and wind", co("First Solar", "FSLR"), co("LONGi"), co("Vestas"), co("Ørsted"), co("GE Vernova", "GEV"), co("Enphase", "ENPH")),
      group("Gas turbines and grid equipment", co("GE Vernova", "GEV"), co("Siemens Energy"), co("Mitsubishi Heavy Industries"), co("Hitachi Energy"), co("Eaton", "ETN"), co("Quanta Services", "PWR")),
      group("Batteries and storage", co("CATL"), co("BYD"), co("LG Energy Solution"), co("Tesla Energy", "TSLA"), co("Fluence", "FLNC"), co("Form Energy")),
      group("Geothermal and other clean firm power", co("Fervo Energy", "FRVO"), co("Ormat", "ORA"), co("Quaise Energy"), co("Bloom Energy", "BE")),
      group("Energy for bitcoin mining", co("MARA Holdings", "MARA"), co("Riot Platforms", "RIOT"), co("IREN", "IREN"), co("TeraWulf", "WULF"), co("Cipher Mining", "CIFR")),
    ],
  },
];

export const landscapeFor = (slug: string): Landscape | undefined => landscapes.find((l) => l.slug === slug);
export const companyCount = (l: Landscape): number => new Set(l.groups.flatMap((g) => g.companies.map((c) => c.name))).size;
