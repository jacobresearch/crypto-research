import sys; sys.path.insert(0, __import__("os").path.dirname(__file__))
from fin_common import build
srcs=[("bcg","https://www.bcg.com/press/1june2026-global-fintech-revenues-surpass-half-trillion-dollars","BCG and FT Partners","2026-06-01","Global fintech revenues surpass half a trillion dollars"),
("gfmag","https://gfmag.com/news/report-fintech-growth-returns-2026/","Global Finance","2026-06","Fintech growth rebounds with 22% revenue surge"),
("mck","https://www.mckinsey.com/industries/financial-services/our-insights/the-next-age-of-fintech-ai-digital-assets-and-new-paths-to-success","McKinsey","2026","The next age of fintech"),
("bcg2023","https://bcg.com/press/3may2023-fintech-1-5-trillion-industry-by-2030","BCG and QED Investors","2023-05-03","Fintech projected to become a $1.5 trillion industry by 2030")]
G={"neo":"Neobanks","brk":"Brokers and trading apps","cx":"Crypto-first super apps","bnpl":"Buy now, pay later","lend":"Lending and credit","wealth":"Wealth and savings","baas":"Banking-as-a-service and core banking","biz":"Business finance","id":"Data, identity and fraud","em":"Emerging-market super apps"}
L={k:v for k,v in G.items()}
rows="""nubank|Nubank|neo|NU|Brazil|https://international.nubank.com.br|Nubank is Latin America's largest digital bank, serving customers in Brazil, Mexico and Colombia.|Bank Latin America digitally.|Accounts, cards, loans|Low cost to serve|Credit risk|Mexico growth|Rate cycles
revolut|Revolut|neo||UK|https://www.revolut.com|Revolut is a UK-based finance app with accounts, cards, trading and crypto in many countries.|Build a global financial super app.|Revolut app|Scale and product range|Regulatory scrutiny|Full UK banking|Competition
chime|Chime|neo|CHYM|US|https://www.chime.com|Chime is a US digital bank account provider earning mainly from card fees.|Serve everyday US consumers.|Accounts, early pay|Large user base|Reliance on interchange|Credit products|Fee rules
monzo|Monzo|neo||UK|https://monzo.com|Monzo is a UK digital bank.|Be the UK's main bank app.|Current accounts|Brand|Smaller abroad|Europe and US|Competition
sofi|SoFi Technologies|neo|SOFI|US|https://www.sofi.com|SoFi is a US digital bank offering loans, accounts, investing and the Galileo platform.|Be a one-stop digital bank.|Loans, accounts, Galileo|Bank charter|Credit exposure|Cross-selling|Credit cycles
wise|Wise|neo||UK|https://wise.com|Wise moves money across borders cheaply and offers multi-currency accounts.|Make international money cheap and fast.|Transfers, accounts|Low costs|Pricing pressure|Platform deals|Stablecoins and banks
starling|Starling Bank|neo||UK|https://www.starlingbank.com|Starling is a UK digital bank that sells its Engine banking software abroad.|Sell its bank software globally.|Accounts, Engine|Profitable|Smaller scale|Engine clients|Competition
robinhood|Robinhood|brk|HOOD|US|https://robinhood.com|Robinhood is a trading app for stocks, options, crypto and prediction markets; see its full business analysis.|Build a global financial super app.|Trading, Gold, crypto|Product speed|Trading-volume swings|Tokenized stocks|Regulation
interactive-brokers|Interactive Brokers|brk|IBKR|US|https://www.interactivebrokers.com|Interactive Brokers is a low-cost global broker for active and professional traders.|Offer the cheapest global access to markets.|Brokerage|Automation and low costs|Founder dependence|Global accounts|Rate cuts
etoro|eToro|brk|ETOR|Israel|https://www.etoro.com|eToro is a social trading app for stocks and crypto.|Make investing social.|Trading app|Social features|Crypto exposure|Europe|Competition
webull|Webull|brk|BULL|US|https://www.webull.com|Webull is a trading app for active retail investors.|Serve active traders.|Trading app|Tools|Scale|Global expansion|Competition
public|Public|brk||US|https://public.com|Public is a US investing app with stocks, bonds and crypto.|Offer multi-asset investing.|Investing app|Product range|Small|Bond and yield products|Competition
trading-212|Trading 212|brk||UK|https://www.trading212.com|Trading 212 is a commission-free trading app popular in Europe.|Grow in Europe.|Trading app|Low cost|Thin margins|ISA users|Competition
coinbase|Coinbase|cx|COIN|US|https://www.coinbase.com|Coinbase is the largest US crypto exchange and custodian; see its full business analysis.|Be the trusted crypto platform.|Exchange, custody, Base|Regulatory standing|Volume swings|Stablecoin income|Competition
kraken|Kraken|cx||US|https://www.kraken.com|Kraken is a crypto exchange expanding into tokenized stocks and futures.|Become a multi-asset platform.|Exchange|Security record|Smaller than Coinbase|xStocks|Regulation
binance|Binance|cx||Global|https://www.binance.com|Binance is the largest crypto exchange by trading volume.|Stay the largest crypto exchange.|Exchange|Liquidity|Regulatory history|Growth markets|Regulation
bybit|Bybit|cx||UAE|https://www.bybit.com|Bybit is a large crypto derivatives exchange based in Dubai.|Grow beyond derivatives.|Exchange|Derivatives liquidity|2025 hack|Licensing|Regulation
okx|OKX|cx||Global|https://www.okx.com|OKX is a global crypto exchange with a self-custody wallet.|Combine exchange and wallet.|Exchange, wallet|Wallet|US limits|US relaunch|Regulation
klarna|Klarna|bnpl|KLAR|Sweden|https://www.klarna.com|Klarna is a buy-now-pay-later and shopping app, listed in New York in 2025.|Become a shopping and banking app.|BNPL, card|Merchant network|Credit losses|Banking products|Regulation
affirm|Affirm|bnpl|AFRM|US|https://www.affirm.com|Affirm offers point-of-sale loans and the Affirm Card.|Replace credit cards with fair loans.|Pay-over-time loans|Partners such as Amazon|Funding costs|Card growth|Credit cycles
afterpay|Afterpay (Block)|bnpl|XYZ|Australia / US|https://www.afterpay.com|Afterpay is Block's buy-now-pay-later service, linked to Cash App.|Drive spending through Cash App.|BNPL|Cash App link|Lower growth|Cash App card|Competition
zip|Zip|bnpl||Australia|https://zip.co|Zip offers buy-now-pay-later in Australia and the US.|Grow in the US.|BNPL|US growth|Scale|US market|Competition
upstart|Upstart|lend|UPST|US|https://www.upstart.com|Upstart uses AI to approve loans that banks and funds then buy.|Price credit with AI.|Lending marketplace|Models|Funding dependence|Auto and home loans|Credit cycles
lendingclub|LendingClub|lend|LC|US|https://www.lendingclub.com|LendingClub is a digital bank focused on personal loans.|Refinance card debt.|Personal loans|Bank charter|Narrow|Deposits|Credit
pagaya|Pagaya|lend|PGY|US / Israel|https://pagaya.com|Pagaya provides AI underwriting to lenders and sells the loans to investors.|Help lenders approve more borrowers.|Underwriting network|Partners|Funding markets|New partners|Credit
figure|Figure Technology|lend|FIGR|US|https://www.figure.com|Figure originates home-equity loans on a blockchain and runs tokenized markets.|Move lending onto blockchain.|HELOCs, Provenance|Speed and cost|Concentration|Tokenized credit|Rates
betterment|Betterment|wealth||US|https://www.betterment.com|Betterment is a US robo-adviser.|Automate investing.|Robo-advice|Brand|Fee pressure|Advisers|Competition
wealthfront|Wealthfront|wealth|WLTH|US|https://www.wealthfront.com|Wealthfront offers automated investing and cash accounts.|Automate wealth building.|Robo-advice, cash|Cash product|Rate sensitivity|Growth|Competition
acorns|Acorns|wealth||US|https://www.acorns.com|Acorns rounds up spending into investments.|Help people start investing.|Round-ups|Subscribers|Small balances|Family products|Competition
moneybox|Moneybox|wealth||UK|https://www.moneyboxapp.com|Moneybox is a UK savings and investing app.|Help UK savers.|ISAs, pensions|UK focus|Small|Pensions|Competition
stash|Stash|wealth||US|https://www.stash.com|Stash offers subscription investing and banking.|Teach people to invest.|Investing app|Subscriptions|Growth|Advice|Competition
thought-machine|Thought Machine|baas||UK|https://www.thoughtmachine.net|Thought Machine sells cloud core banking software to large banks.|Replace banks' core systems.|Vault Core|Big-bank clients|Long sales cycles|Core modernisation|Competition
mambu|Mambu|baas||Germany|https://mambu.com|Mambu sells cloud banking software.|Power digital lenders and banks.|Core banking|Clients|Competition|Modernisation|Rivals
unit|Unit|baas||US|https://www.unit.co|Unit lets software companies offer bank accounts and cards.|Embed banking in software.|Embedded banking|Developer tools|Partner-bank rules|Embedded finance|Regulation
synctera|Synctera|baas||US|https://www.synctera.com|Synctera connects fintechs with partner banks.|Simplify banking partnerships.|BaaS platform|Tools|Regulation|Embedded finance|Competition
temenos|Temenos|baas||Switzerland|https://www.temenos.com|Temenos sells banking software to banks worldwide.|Move banks to its cloud.|Core banking|Installed base|Slow growth|Cloud|Competition
ncino|nCino|baas|NCNO|US|https://www.ncino.com|nCino sells cloud software for bank lending.|Digitise bank lending.|Lending software|Bank clients|Bank budgets|AI|Competition
brex|Brex|biz||US|https://www.brex.com|Brex offers corporate cards and spend management.|Run business spending.|Cards, software|Product|Competition|Enterprise|Ramp
ramp|Ramp|biz||US|https://ramp.com|Ramp offers corporate cards and finance automation.|Save businesses time and money.|Cards, AP|Growth|Competition|AI agents|Brex and banks
mercury|Mercury|biz||US|https://mercury.com|Mercury offers banking for startups.|Be the startup bank.|Business accounts|Founder base|Partner-bank reliance|Charter|Competition
bill-com|Bill.com|biz|BILL|US|https://www.bill.com|Bill.com automates bills and payments for small businesses.|Automate SMB finance.|AP and AR|Network|Slower growth|Payments|Competition
tide|Tide|biz||UK|https://www.tide.co|Tide offers business accounts in the UK and India.|Serve small businesses.|Business accounts|SMB base|Scale|India|Competition
plaid|Plaid|id||US|https://plaid.com|Plaid connects apps to bank accounts.|Be the data network for finance.|Account linking|Network|Bank data fees|Open banking|Rule changes
experian|Experian|id||Ireland|https://www.experianplc.com|Experian is a global credit bureau and data company.|Supply credit and identity data.|Credit data|Data scale|Regulation|Fraud tools|Competition
alloy|Alloy|id||US|https://www.alloy.com|Alloy provides identity and fraud decisioning for banks.|Stop fraud at onboarding.|Identity platform|Integrations|Competition|Fraud growth|Rivals
socure|Socure|id||US|https://www.socure.com|Socure verifies identities with AI.|Verify everyone online.|Identity verification|Data|Competition|Deepfake fraud|Rivals
persona|Persona|id||US|https://withpersona.com|Persona offers identity verification tools.|Verify identity online.|Identity platform|Flexibility|Competition|AI fraud|Rivals
onfido|Onfido (Entrust)|id||UK|https://onfido.com|Onfido, owned by Entrust, verifies identity documents.|Verify documents and faces.|ID verification|Coverage|Part of Entrust|Regulation|Competition
grab|Grab|em|GRAB|Singapore|https://www.grab.com|Grab is a Southeast Asian super app with rides, delivery and GXS digital banks.|Be Southeast Asia's super app.|Rides, payments, banks|Scale|Thin margins|Digital banks|Competition
sea-seamoney|Sea (Monee)|em|SE|Singapore|https://www.sea.com|Sea runs Shopee and Monee, its digital finance arm.|Lend and pay across Shopee.|Monee credit|Shopee base|Credit risk|Lending|Regulation
mercado-pago|Mercado Pago (MercadoLibre)|em|MELI|Argentina|https://www.mercadopago.com|Mercado Pago is MercadoLibre's payments and lending arm in Latin America.|Be Latin America's digital bank.|Wallet, credit|Marketplace base|Credit risk|Bank licences|Nubank
paytm|Paytm|em||India|https://paytm.com|Paytm is an Indian payments and financial services app.|Serve Indian consumers and merchants.|Payments, devices|Merchant base|Regulatory setbacks|UPI lending|Competition
m-pesa|M-Pesa (Safaricom)|em||Kenya|https://www.safaricom.co.ke|M-Pesa is East Africa's dominant mobile money service.|Serve East Africa.|Mobile money|Ubiquity|Concentration|Lending|Regulation"""
def market(S): return {"intro":"Fintech covers digital banks, brokers, lenders, payment apps and the infrastructure behind them. It is still a small slice of financial services revenue but is growing far faster than incumbents.",
 "figures":[{"label":"Global fintech revenue, 2025","value":"$504bn","note":"+22% (BCG and FT Partners)","url":S["gfmag"]["url"],"publisher":"Global Finance"},
  {"label":"Share of financial-services revenue","value":"~4%","note":"Up from about 3% a year earlier","url":S["bcg"]["url"],"publisher":"BCG"},
  {"label":"Alternative estimate, 2025","value":"~$650bn","note":"McKinsey, using a wider definition","url":S["mck"]["url"],"publisher":"McKinsey"},
  {"label":"Payments, the largest vertical","value":"~$250bn","note":"McKinsey, 2025","url":S["mck"]["url"],"publisher":"McKinsey"}],
 "outlook":[{"text":"BCG and QED Investors have forecast fintech revenue of about $1.5 trillion by 2030, around 7% of financial services.","url":S["bcg2023"]["url"],"publisher":"BCG"}]}
build(rows,G,L,market,{},"/home/claude/crypto-research/website/lib/sectorProfiles/fintech.json",srcs)
