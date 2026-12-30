import unittest
from datetime import date, datetime, timezone

from app.ingestion import anthropic_economic_index as aei
from app.ingestion import erc8004
from app.ingestion import mcp_registry as mcp
from app.ingestion import x402_bazaar as x402

TODAY = date(2026, 12, 30)


class Erc8004(unittest.TestCase):
    STATS = {"chain_stats": [
        {"chain_id": 8453, "name": "Base", "is_testnet": False, "total_agents": 300_000, "daily_new_agents": 10,
         "total_feedbacks": 5, "mcp_agents": 2, "a2a_agents": 3},
        {"chain_id": 1, "name": "Ethereum Mainnet", "is_testnet": False, "total_agents": 200_000, "daily_new_agents": 1},
        {"chain_id": 84532, "name": "Base Sepolia", "is_testnet": True, "total_agents": 7_000},
        {"chain_id": 1868, "name": "Soneium", "is_testnet": False, "total_agents": 0},
    ]}

    def test_mainnets_only_largest_first(self):
        m = erc8004.build_metadata(self.STATS, TODAY)
        self.assertEqual([c["name"] for c in m["chains"]], ["Base", "Ethereum"])
        self.assertEqual((m["agents"], m["new_agents"], m["testnet_agents"], m["networks"]), (500_000, 11, 7_000, 2))

    def test_checks(self):
        m = erc8004.build_metadata(self.STATS, TODAY)
        problems = erc8004.find_problems(m, {"agents": 900_000})
        self.assertTrue(any("networks" in p for p in problems))
        self.assertTrue(any("fell" in p for p in problems))
        self.assertFalse(any("fell" in p for p in erc8004.find_problems(m, {"agents": 520_000})))


class Bazaar(unittest.TestCase):
    def item(self, url, calls, payers, network="eip155:8453", amount="5000",
             asset="0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"):
        return {"resource": url, "accepts": [{"network": network, "amount": amount, "asset": asset}],
                "quality": {"l30DaysTotalCalls": calls, "l30DaysUniquePayers": payers}}

    def test_services_networks_and_prices(self):
        items = [
            self.item("https://a.com/x", 90, 40),
            self.item("https://a.com/y", 5, 60),
            self.item("https://b.com/z", 5, 3, network="solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp", amount="10000",
                      asset="EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"),
            self.item("https://test.com/t", 1000, 1, network="eip155:84532"),
            self.item("https://c.com/odd", 0, 0, amount="900000000000000000", asset="0xother"),
        ]
        m = x402.build_metadata(items, TODAY)
        self.assertEqual((m["resources"], m["services"], m["calls_30d"]), (4, 3, 100))
        self.assertEqual(m["networks"], {"Base": 3, "Solana": 1})
        a = m["top_services"][0]
        # Payers are the busiest resource's, not a sum that would double-count.
        self.assertEqual((a["host"], a["calls"], a["payers"], a["resources"]), ("a.com", 95, 60, 2))
        self.assertEqual(m["top_share"]["1"], 95.0)
        # Only USDC prices count, so the odd asset does not skew the median.
        self.assertEqual(m["median_price_usd"], 0.005)


class EconomicIndex(unittest.TestCase):
    def row(self, month, metric, value):
        return {"date_start": f"{month}-01", "metric_id": metric, "value": value}

    def test_by_month_keeps_known_metrics(self):
        months = aei.by_month([
            self.row("2026-05", "collaboration_bucket_automation_pct", 80.0),
            self.row("2026-04", "collaboration_bucket_automation_pct", 78.0),
            self.row("2026-04", "usage_pct", 100.0),
            self.row("2026-04", "ai_autonomy_mean", 3.0),
        ])
        self.assertEqual(list(months), ["2026-04", "2026-05"])
        self.assertEqual(months["2026-04"], {"automation": 78.0, "ai_autonomy": 3.0})

    def metadata(self, automation=80.0, augmentation=20.0, months=3, through="2026-10-31"):
        sources = {s: {f"2026-0{i + 1}": {"automation": automation, "augmentation": augmentation} for i in range(months)}
                   for s in aei.SOURCES}
        return aei.build_metadata({"release": "2026-10", "version": "1.0", "data_through": through}, "v1.0", sources, [], TODAY)

    def test_checks(self):
        self.assertEqual(aei.find_problems(self.metadata(), None), [])
        self.assertTrue(aei.find_problems(self.metadata(months=2), None))
        self.assertTrue(aei.find_problems(self.metadata(augmentation=10.0), None))
        self.assertTrue(aei.find_problems(self.metadata(through="2026-09-30"), {"data_through": "2026-10-31"}))


class McpRegistry(unittest.TestCase):
    def entry(self, name, published, latest, remote=False, package=False, status="active"):
        server = {"name": name}
        if remote:
            server["remotes"] = [{"type": "streamable-http", "url": "https://x"}]
        if package:
            server["packages"] = [{"registryType": "npm"}]
        return {"server": server, "_meta": {mcp.META: {"publishedAt": published, "updatedAt": published,
                                                       "isLatest": latest, "status": status}}}

    def test_versions_merge_into_one_server(self):
        servers = mcp.merge([
            self.entry("a/one", "2026-03-02T00:00:00Z", latest=False, package=True),
            self.entry("a/one", "2026-11-05T00:00:00Z", latest=True, remote=True),
            self.entry("b/two", "2026-12-20T00:00:00Z", latest=True, package=True),
            self.entry("c/gone", "2026-01-01T00:00:00Z", latest=True, status="deleted"),
        ], TODAY)
        one = servers["a/one"]
        self.assertEqual((one["first_published"], one["updated_at"]), ("2026-03-02T00:00:00Z", "2026-11-05T00:00:00Z"))
        # Details come from the latest version only.
        self.assertEqual((one["remote"], one["package"]), (True, False))

        m = mcp.build_metadata(servers.values(), TODAY)
        self.assertEqual((m["servers"], m["remote"], m["package"], m["new_30d"]), (2, 1, 1, 1))
        self.assertEqual(m["new_by_month"], {"2026-03": {"all": 1, "remote": 1}, "2026-12": {"all": 1, "remote": 0}})

    def test_database_rows_with_datetimes(self):
        rows = [{"name": "a", "first_published": datetime(2026, 12, 1, tzinfo=timezone.utc), "status": "active",
                 "remote": True, "package": True}]
        m = mcp.build_metadata(rows, TODAY)
        self.assertEqual((m["servers"], m["both"], m["new_by_month"]), (1, 1, {"2026-12": {"all": 1, "remote": 1}}))


if __name__ == "__main__":
    unittest.main()
