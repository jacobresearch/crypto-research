import sys; sys.path.insert(0, __import__("os").path.dirname(__file__))
from fin_common import build
srcs=[("bcgp","https://www.bcg.com/publications/2026/global-payments-market-outlook-2030","BCG","2026-09","Global Payments Report 2026: market outlook to 2030"),
("bcgpress","https://www.bcg.com/press/23september2026-global-payments-growth-slow","BCG","2026-09-23","Global payments growth to slow to 5%"),
("mckp","https://paymentsdive.com/news/payments-income-bolsters-banks/832378","Payments Dive (McKinsey)","2026-09","Payments income bolsters banks"),
("stable","https://www.mckinsey.com/featured-insights/charts/stablecoins-find-their-niche","McKinsey","2026-02","Stablecoins find their niche")]
G={"net":"Card networks","acq":"Merchant acquirers and processors","psp":"Online payment platforms","wal":"Wallets","rtp":"Real-time and account-to-account","xb":"Cross-border and remittance","iss":"Card issuing and processing","b2b":"Business payments and AP","sc":"Stablecoin and crypto payments","risk":"Fraud, risk and tokens"}
L=dict(G)
rows="""visa|Visa|net|V|US|https://www.visa.com|Visa runs the largest card network, earning fees on payments without taking credit risk.|Stay the network for all money movement.|Card network, Visa Direct|Global acceptance|Fee regulation|Stablecoin settlement, agentic payments|Real-time payments
mastercard|Mastercard|net|MA|US|https://www.mastercard.com|Mastercard runs the second-largest card network plus data and security services.|Grow beyond cards into all flows.|Network, services|Acceptance and services|Fee regulation|Agentic payments|A2A payments
american-express|American Express|net|AXP|US|https://www.americanexpress.com|American Express issues premium cards and runs its own network.|Serve premium spenders.|Cards and network|Affluent customers|Narrower acceptance|Younger members|Credit cycles
unionpay|UnionPay|net||China|https://www.unionpayintl.com|UnionPay is China's card network.|Serve Chinese cardholders worldwide.|Card network|China scale|Wallets at home|Cross-border|Alipay and WeChat
capital-one-discover|Discover (Capital One)|net|COF|US|https://www.capitalone.com|Capital One bought Discover in 2025, gaining its own card network.|Move cards onto its network.|Discover network|Owned network|Integration|Network migration|Visa and Mastercard
fiserv|Fiserv|acq||US|https://www.fiserv.com|Fiserv processes payments for banks and merchants and owns Clover.|Serve banks and merchants.|Clover, processing|Bank relationships|Clover slowdown|Reset plan|Competition
global-payments|Global Payments (Worldpay)|acq|GPN|US|https://www.globalpayments.com|Global Payments is combining with Worldpay in a deal announced in 2025, while selling its issuer business.|Focus on merchant payments.|Merchant acquiring|Scale|Integration risk|Worldpay deal|Stripe and Adyen
nexi|Nexi|acq||Italy|https://www.nexi.it|Nexi is Europe's largest merchant acquirer.|Lead European acquiring.|Acquiring|European scale|Slow growth|SMBs|Competition
worldline|Worldline|acq||France|https://worldline.com|Worldline processes payments in Europe and is restructuring.|Restore growth.|Acquiring|Footprint|Losses|Disposals|Competition
elavon|Elavon (U.S. Bank)|acq||US|https://www.elavon.com|Elavon is U.S. Bank's merchant acquirer.|Serve merchants through banks.|Acquiring|Bank backing|Slower tech|Bank cross-sell|Competition
stripe|Stripe|psp||US|https://stripe.com|Stripe processes online payments for internet businesses and owns Bridge and Privy for stablecoins.|Build the economic infrastructure of the internet.|Payments, Bridge, Tempo|Developer base|Private|Stablecoins and agents|Adyen
adyen|Adyen|psp||Netherlands|https://www.adyen.com|Adyen is a single global payment platform for large merchants.|Serve the largest merchants.|Unified commerce|Single platform|Price pressure|US growth|Stripe
paypal|PayPal|psp|PYPL|US|https://www.paypal.com|PayPal runs online checkout, Venmo and Braintree, and issues the PYUSD stablecoin.|Regain growth in checkout.|Checkout, Venmo, PYUSD|Brand|Share loss|Venmo monetisation|Apple Pay
checkout-com|Checkout.com|psp||UK|https://www.checkout.com|Checkout.com processes online payments for large merchants.|Serve enterprise merchants.|Payments|Enterprise clients|Competition|Stablecoin settlement|Stripe and Adyen
block|Block|psp|XYZ|US|https://block.xyz|Block runs Square for merchants and Cash App for consumers.|Build bitcoin-friendly finance.|Square, Cash App|Two networks|Slower growth|Cash App lending|Competition
shopify-payments|Shopify Payments|psp|SHOP|Canada|https://www.shopify.com/payments|Shopify Payments processes payments for Shopify merchants.|Power commerce payments.|Shopify Payments|Merchant base|Reliance on Stripe|Stablecoin checkout|Competition
apple-pay|Apple Pay|wal|AAPL|US|https://www.apple.com/apple-pay|Apple Pay is the leading mobile wallet in many Western markets.|Keep payments on the iPhone.|Wallet|iPhone base|NFC access rules|Pay Later features|Regulation
google-pay|Google Pay|wal|GOOGL|US|https://pay.google.com|Google Pay is Google's wallet for Android and the web.|Simplify checkout.|Wallet|Android base|Fragmented|UPI in India|Apple
alipay|Alipay (Ant Group)|wal||China|https://www.alipay.com|Alipay, run by Ant Group, is one of China's two big payment apps.|Serve China's consumers.|Wallet|Scale|Regulation|Cross-border|WeChat Pay
wechat-pay|WeChat Pay (Tencent)|wal||China|https://pay.weixin.qq.com|WeChat Pay is built into Tencent's WeChat.|Pay inside WeChat.|Wallet|WeChat users|Regulation|Tourists|Alipay
pix|Pix (Banco Central do Brasil)|rtp||Brazil|https://www.bcb.gov.br/en/financialstability/pix_en|Pix is Brazil's central-bank instant payment system.|Make payments instant and free.|Instant payments|Mass adoption|Fraud|Installments|Card displacement
upi|UPI (NPCI)|rtp||India|https://www.npci.org.in|UPI is India's real-time payment network, run by NPCI.|Digitise India's payments.|UPI|Huge volumes|No merchant fees|Credit on UPI|Concentration
fednow|FedNow|rtp||US|https://www.frbservices.org/financial-services/fednow|FedNow is the Federal Reserve's instant payment service.|Bring instant payments to US banks.|Instant payments|Fed backing|Slow adoption|Bank uptake|RTP network
zelle|Zelle (Early Warning)|rtp||US|https://www.zellepay.com|Zelle is a bank-owned US person-to-person payment network.|Keep P2P with banks.|P2P payments|Bank distribution|Scam concerns|Business payments|Venmo
truelayer|TrueLayer|rtp||UK|https://truelayer.com|TrueLayer offers open-banking payments in the UK and Europe.|Make pay-by-bank mainstream.|Pay by bank|Coverage|Adoption|Variable recurring payments|Cards
tink|Tink (Visa)|rtp||Sweden|https://tink.com|Tink, owned by Visa, provides open-banking data and payments.|Power open banking.|Open banking|Visa backing|Adoption|Pay by bank|Competition
remitly|Remitly|xb|RELY|US|https://www.remitly.com|Remitly sends money home for migrants via its app.|Digitise remittances.|Remittances|Growth|Pricing|Stablecoins|Competition
western-union|Western Union|xb|WU|US|https://www.westernunion.com|Western Union is the largest legacy remittance company and plans a stablecoin.|Defend remittances.|Remittances|Network|Decline|USDPT stablecoin|Digital rivals
ripple|Ripple|xb||US|https://ripple.com|Ripple offers cross-border payments, custody and the RLUSD stablecoin.|Move value across borders.|Ripple Payments, RLUSD|Bank network|XRP dependence|Stablecoin payments|Competition
airwallex|Airwallex|xb||Singapore / Australia|https://www.airwallex.com|Airwallex offers global business accounts and payments.|Serve cross-border businesses.|Business accounts|Licences|Competition|US growth|Wise
dlocal|dLocal|xb|DLO|Uruguay|https://dlocal.com|dLocal processes payments for global merchants in emerging markets.|Connect merchants to emerging markets.|Payments|Local methods|Concentration|Growth|Competition
marqeta|Marqeta|iss|MQ|US|https://www.marqeta.com|Marqeta processes cards for fintechs such as Block.|Power modern card programmes.|Issuer processing|Clients|Concentration|Europe|Competition
lithic|Lithic|iss||US|https://www.lithic.com|Lithic offers card-issuing APIs.|Simplify card issuing.|Card APIs|Developer tools|Small|Growth|Competition
galileo|Galileo (SoFi)|iss|SOFI|US|https://www.galileo-ft.com|Galileo is SoFi's issuer processing platform.|Serve fintech card programmes.|Processing|SoFi backing|Client losses|Growth|Competition
highnote|Highnote|iss||US|https://highnote.com|Highnote offers card issuing and processing.|Modernise card issuing.|Issuing platform|Modern stack|Small|Growth|Competition
thredd|Thredd|iss||UK|https://www.thredd.com|Thredd processes cards for fintechs in Europe.|Serve European fintech issuers.|Processing|Clients|Competition|Growth|Rivals
avidxchange|AvidXchange|b2b||US|https://www.avidxchange.com|AvidXchange automates accounts payable for mid-size firms and was taken private in 2025.|Digitise B2B payments.|AP automation|Supplier network|Private|Growth|Competition
corpay|Corpay|b2b|CPAY|US|https://www.corpay.com|Corpay provides business payments, fuel cards and cross-border services.|Control business spending.|Payments, cards|Profitability|Legacy fuel|Cross-border|Competition
flywire|Flywire|b2b|FLYW|US|https://www.flywire.com|Flywire handles international payments for universities, hospitals and travel.|Handle complex payments.|Vertical payments|Niches|Visa policy exposure|Growth|Competition
payoneer|Payoneer|b2b|PAYO|US|https://www.payoneer.com|Payoneer pays cross-border sellers and freelancers.|Serve global SMBs.|Accounts, payouts|Reach|Pricing|SMB services|Competition
circle|Circle|sc|CRCL|US|https://www.circle.com|Circle issues USDC and runs payments and Arc; see its full business analysis.|Make USDC the internet dollar.|USDC, CPN|Regulated issuer|Rate sensitivity|Payments|Tether
bridge|Bridge (Stripe)|sc||US|https://www.bridge.xyz|Bridge, owned by Stripe, lets companies issue and move stablecoins.|Power stablecoin payments.|Stablecoin APIs|Stripe backing|Early|Issuance|Competition
bvnk|BVNK|sc||UK|https://www.bvnk.com|BVNK provides stablecoin payment infrastructure.|Move money with stablecoins.|Stablecoin rails|Clients|Competition|Growth|Rivals
bitpay|BitPay|sc||US|https://bitpay.com|BitPay processes crypto payments for merchants.|Enable crypto checkout.|Crypto payments|Experience|Low usage|Stablecoins|Competition
coinbase-payments|Coinbase Payments|sc|COIN|US|https://www.coinbase.com/payments|Coinbase Payments lets merchants accept USDC on Base.|Bring stablecoins to checkout.|Stablecoin checkout|Base network|Early|Shopify|Competition
forter|Forter|risk||US|https://www.forter.com|Forter provides fraud prevention for online merchants.|Stop online fraud.|Fraud platform|Network data|Competition|Agentic commerce|Rivals
riskified|Riskified|risk|RSKD|Israel|https://www.riskified.com|Riskified guarantees e-commerce orders against fraud.|Approve more orders.|Chargeback guarantee|Model|Slow growth|Policy tools|Competition
sift|Sift|risk||US|https://sift.com|Sift provides AI fraud detection.|Prevent digital fraud.|Fraud platform|Data|Competition|AI fraud|Rivals
featurespace|Featurespace (Visa)|risk||UK|https://www.featurespace.com|Featurespace, owned by Visa, detects financial crime with machine learning.|Detect fraud in real time.|ARIC|Visa backing|Integration|Real-time payments|Competition
sardine|Sardine|risk||US|https://www.sardine.ai|Sardine offers fraud and compliance tools for fintechs and crypto.|Stop payment fraud.|Risk platform|Crypto expertise|Small|Growth|Rivals"""
def market(S): return {"intro":"Payments is the largest revenue pool in financial services, earned from card fees, account interest, cross-border and merchant services. Growth is slowing as instant payments and new rails cut fees.",
 "figures":[{"label":"Global payments revenue, 2025","value":"~$2.0tn","note":"BCG definition","url":S["bcgp"]["url"],"publisher":"BCG"},
  {"label":"Alternative estimate, 2025","value":"$2.6tn","note":"McKinsey, wider definition; +3% on 2024","url":S["mckp"]["url"],"publisher":"Payments Dive"},
  {"label":"Stablecoin payments, 2025","value":"$390bn","note":"0.02% of global payments (McKinsey and Artemis)","url":S["stable"]["url"],"publisher":"McKinsey"}],
 "outlook":[{"text":"BCG expects payments revenue of about $2.6 trillion by 2030, growing about 5% a year.","url":S["bcgpress"]["url"],"publisher":"BCG"},
  {"text":"McKinsey expects payments revenue to reach about $3.2 trillion by 2030.","url":S["mckp"]["url"],"publisher":"Payments Dive"}]}
build(rows,G,L,market,{},"/home/claude/crypto-research/website/lib/sectorProfiles/payments.json",srcs)
