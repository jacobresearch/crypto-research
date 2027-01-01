// Editorial review of official product pages. An omitted key is unknown, never a negative.
export const reviewed = "2027-01-01";
export const products = ["Stocks", "Crypto", "Options", "Events", "Cards", "Savings", "Loans"] as const;
export type Product = typeof products[number];
export type Evidence = { detail: string; url: string; limited?: boolean };
export type Platform = {
  name: string;
  market: "US" | "UK" | "Brazil";
  offers: Partial<Record<Product, Evidence>>;
};

const source = (detail: string, url: string, limited = false) => ({ detail, url, limited });
const hood = "https://robinhood.com/us/en/support/articles/investments-you-can-make-on-robinhood/";
const ib = "https://www.interactivebrokers.com/support/faq/content/products-trade-ibkr-23298959";
const schwab = "https://www.schwab.com/brokerage/what-is-a-brokerage-account";
const etoro = "https://www.etoro.com/en-us/trading/markets/";
const sofi = "https://www.sofi.com/products/";
const coin = "https://www.coinbase.com/blog/coinbase-opens-stock-trading-to-everyone-in-the-us-partners-with-yahoo-finance-to-power-discovery";
const kraken = "https://www.kraken.com/stocks";
const nu = "https://nubank.com.br/";

export const platforms: Platform[] = [
  { name: "Robinhood", market: "US", offers: {
    Stocks: source("Stocks and ETFs", hood),
    Crypto: source("Separate Robinhood Crypto account", hood),
    Options: source("Listed options", hood),
    Events: source("Requires a Robinhood Derivatives account", "https://robinhood.com/us/en/support/articles/trading-event-contracts/", true),
    Cards: source("Robinhood Gold credit card", "https://robinhood.com/creditcard/"),
  }},
  { name: "Coinbase", market: "US", offers: {
    Stocks: source("US stocks and ETFs", coin),
    Crypto: source("Crypto alongside equities", coin),
    Events: source("State restrictions apply", "https://help.coinbase.com/en/coinbase/trading-and-funding/prediction-markets/intro", true),
    Cards: source("Coinbase One credit card", "https://help.coinbase.com/en/creditcard/overview", true),
  }},
  { name: "Interactive Brokers", market: "US", offers: {
    Stocks: source("Global stocks and ETFs", ib),
    Crypto: source("Crypto through an integrated account", ib),
    Options: source("Listed options", ib),
    Events: source("Forecast and event contracts", "https://www.interactivebrokers.com/predictionmarkets/en/home.php"),
  }},
  { name: "Charles Schwab", market: "US", offers: {
    Stocks: source("Brokerage account", schwab),
    Options: source("Options trading", schwab),
    Crypto: source("Schwab Crypto spot trading, phased rollout", "https://content.schwab.com/web/retail/public/about-schwab/SEC_Form10Q_093026.pdf#page=8", true),
    Cards: source("Investor Checking debit card", "https://www.schwab.com/checking"),
  }},
  { name: "eToro", market: "US", offers: {
    Stocks: source("US equities and fractional shares", etoro),
    Crypto: source("Crypto investing", etoro),
    Options: source("eToro Options", "https://www.etoro.com/en-us/options/"),
  }},
  { name: "Kraken", market: "US", offers: {
    Stocks: source("US stocks and ETFs", kraken),
    Crypto: source("Crypto in the Kraken app", kraken),
  }},
  { name: "Binance.US", market: "US", offers: {
    Crypto: source("US exchange, distinct from Binance.com", "https://www.binance.us/"),
  }},
  { name: "SoFi", market: "US", offers: {
    Stocks: source("Stock trading", sofi), Crypto: source("SoFi Crypto", sofi),
    Cards: source("Credit cards", sofi), Savings: source("Checking and Savings", sofi),
    Loans: source("Personal and student loans", sofi),
  }},
  { name: "PayPal", market: "US", offers: {
    Crypto: source("Buy and sell crypto", "https://www.paypal.com/us/cshelp/article/paypal-cryptocurrency-faqs-help565"),
    Cards: source("Debit and credit cards", "https://www.paypal.com/us/home?tab=personal"),
    Savings: source("PayPal Savings", "https://www.paypal.com/us/cshelp/article/paypal-savings-faqs-help777"),
  }},
  { name: "Chime", market: "US", offers: {
    Cards: source("Visa debit card", "https://www.chime.com/online-banking/debit-card/"),
    Savings: source("Savings account through partner banks", "https://www.chime.com/"),
    Loans: source("Instant Loans for eligible members", "https://www.chime.com/lending/instant-loans/", true),
  }},
  { name: "Revolut", market: "UK", offers: {
    Stocks: source("Stock trading", "https://www.revolut.com/en-GB/stock-trading/"),
    Crypto: source("Crypto trading", "https://www.revolut.com/en-GB/crypto/"),
    Cards: source("Crypto debit card", "https://www.revolut.com/crypto/crypto-card/"),
    Savings: source("Savings accounts", "https://www.revolut.com/en-GB/savings/"),
  }},
  { name: "Nubank", market: "Brazil", offers: {
    Crypto: source("Nubank Cripto", "https://nubank.com.br/nu/nubank-criptomoeda"),
    Cards: source("Credit cards", nu), Loans: source("Consumer lending", nu),
  }},
];
