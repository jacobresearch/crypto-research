from datetime import date

from app.ingestion import gpu_prices as gp
from app.ingestion import inference_prices as ip


def test_gpu_observations():
    akash = {"models": [{"model": "h100", "ram": "80Gi", "interface": "SXM5", "availability": {"total": 56, "available": 12},
                         "providerAvailability": {"total": 3}, "price": {"min": 2.56, "max": 3.16, "weightedAverage": 2.73}},
                        {"model": "t4", "price": {"weightedAverage": 0.2}}]}
    rows = gp.from_akash(akash, "2027-01-02")
    assert len(rows) == 1 and rows[0]["gpu"] == "H100" and rows[0]["variant"] == "80Gi SXM5" and rows[0]["gpus_listed"] == 56
    vast = gp.from_vast({"H100": [{"dph_total": 2.078, "num_gpus": 1}, {"dph_total": 16.0, "num_gpus": 8}, {"dph_total": 2.4, "num_gpus": 1}],
                         "B200": []}, "2027-01-02")
    h100 = vast[0]
    assert (h100["usd_per_gpu_hour"], h100["low"], h100["high"], h100["offers"]) == (2.078, 2.0, 2.4, 3)
    assert vast[1]["usd_per_gpu_hour"] is None and vast[1]["offers"] == 0
    config = {"prices": [{"provider": "CoreWeave", "gpu": "H100", "pricing_model": "spot", "instance_usd_per_hour": 22.24,
                          "gpus_per_instance": 8, "checked": date(2027, 1, 1), "source": "x"}]}
    listed = gp.from_list_prices(config, set())
    assert listed[0]["usd_per_gpu_hour"] == 2.78 and listed[0]["observed"] == "2027-01-01"
    assert gp.from_list_prices(config, {("2027-01-01", "CoreWeave", "H100", "", "spot")}) == []


def test_inference_observations():
    listing = {"data": [{"id": "deepseek/deepseek-chat-v3-0324"}, {"id": "deepseek/deepseek-r1:free"}, {"id": "anthropic/claude"}]}
    assert ip.models_to_read(listing) == ["deepseek/deepseek-chat-v3-0324"]
    answer = {"data": {"endpoints": [
        {"provider_name": "GMICloud", "pricing": {"prompt": "0.00000029", "completion": "0.00000114"}, "context_length": 128000,
         "quantization": "fp8", "uptime_last_1d": 89.8},
        {"provider_name": "Chutes", "pricing": {"prompt": "0.0000002", "completion": "0.0000008"}},
        {"provider_name": "Odd", "pricing": {"prompt": "-1", "completion": "-1"}}]}}
    rows = ip.observations("deepseek/deepseek-chat-v3-0324", answer, "2027-01-02", {"Chutes"})
    assert rows[0]["input_usd_per_m"] == 0.29 and rows[0]["output_usd_per_m"] == 1.14 and rows[1]["crypto_native"]
    assert rows[2]["output_usd_per_m"] is None
    s = ip.summarise(rows)["deepseek/deepseek-chat-v3-0324"]
    assert s["providers"] == 2 and s["cheapest_output"] == 0.8 and s["crypto_native"] == {"Chutes": [0.2, 0.8]}


def test_ionet_snapshot():
    from app.ingestion import ionet_network as io
    answer = {"status": "succeeded", "data": [{"id": 1, "name": "io.net", "active_gpu": 1706, "active_cpu": 6, "total_gpu": 1061267,
                                               "total_cpu": 142290, "verified_gpu": 327085, "verified_cpu": 77696}]}
    assert io.snapshot(answer)["active_gpu"] == 1706 and io.snapshot(answer)["total_gpu"] == 1061267
