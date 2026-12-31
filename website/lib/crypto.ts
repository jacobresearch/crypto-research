/** The crypto_market signal's metadata, written by market-terminal/app/ingestion/crypto_market.py. */
export type CryptoMarketData = {
  as_of: string;
  global: {
    market_cap_usd_bn: number;
    volume_24h_usd_bn: number;
    market_cap_change_24h_pct: number;
    btc_share_pct: number;
    eth_share_pct: number;
    btc_price_usd: number;
  };
  /** Month (YYYY-MM) to Bitcoin's price at the month's last day, for finished months. */
  btc_month_end_usd: Record<string, number>;
  /** The most trusted spot exchanges on CoinGecko's ranking, most trusted first. */
  exchanges: {
    id: string;
    name: string;
    country: string | null;
    trust_rank: number | null;
    volume_24h_usd_bn: number;
    /** Month to US$ billions traded, for finished months. */
    monthly_volume_usd_bn: Record<string, number>;
  }[];
  /** Month to on-chain exchange volume, US$ billions, off-chain venues left out. */
  dex_monthly_usd_bn: Record<string, number>;
  /** Largest on-chain venues by 30-day volume, versions of one protocol combined. */
  dex_venues: { name: string; volume_30d_usd_bn: number; chain_count: number }[];
  dex_offchain_left_out: string[];
  derivatives: { name: string; open_interest_usd_bn: number; volume_24h_usd_bn: number }[];
  treasuries: Record<
    "bitcoin" | "ethereum",
    {
      total_holdings: number;
      total_value_usd_bn: number;
      share_of_supply_pct: number | null;
      company_count: number;
      companies: {
        name: string;
        symbol: string | null;
        country: string | null;
        holdings: number;
        value_usd_bn: number;
        share_of_supply_pct: number | null;
      }[];
    }
  >;
  sources: { coingecko: string; defillama: string };
  /** Day (YYYY-MM-DD) to totals recorded since the first run. */
  daily: Record<string, { market_cap_usd_bn: number; open_interest_usd_bn: number; company_btc: number; company_eth: number }>;
};
