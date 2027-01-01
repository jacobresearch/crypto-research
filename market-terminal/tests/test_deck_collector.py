import json

from app import deck_collector as dc

PDF = b"%PDF-1.7 fake deck"

Q4 = {"GetFinancialReportListResult": [
    {"ReportYear": 2026, "Documents": [
        {"DocumentCategory": "presentation", "DocumentFileType": "PDF", "DocumentTitle": "Earnings Presentation",
         "DocumentPath": "https://s27.q4cdn.com/1/files/Q3_26-Earnings-Deck.pdf"},
        {"DocumentCategory": "transcript", "DocumentFileType": "PDF", "DocumentTitle": "Earnings Presentation Transcript",
         "DocumentPath": "https://s27.q4cdn.com/1/files/Q3_26-Earnings-Presentation-Transcript.pdf"},
        {"DocumentCategory": "tenq", "DocumentFileType": "PDF", "DocumentTitle": "10-Q",
         "DocumentPath": "https://s27.q4cdn.com/1/files/10Q.pdf"},
        {"DocumentCategory": "webcast", "DocumentFileType": None, "DocumentTitle": "Earnings Webcast",
         "DocumentPath": "https://www.youtube.com/live/x"},
        # Meta files its slides as a "Financial Report" titled Earnings Slides
        {"DocumentCategory": "Financial Report", "DocumentFileType": "PDF", "DocumentTitle": "Earnings Slides",
         "DocumentPath": "https://s21.q4cdn.com/2/files/Earnings-Presentation-Q3-2026.pdf"},
        {"DocumentCategory": "Financial Report", "DocumentFileType": "XLSX", "DocumentTitle": "Income Statement",
         "DocumentPath": "https://s21.q4cdn.com/2/files/PL.xlsx"},
    ]},
    {"ReportYear": 2026, "Documents": [
        {"DocumentCategory": "other", "DocumentFileType": "PDF", "DocumentTitle": "Combined Proxy Statement / Annual Report",
         "DocumentPath": "https://s205.q4cdn.com/3/files/PYPL.pdf"}]},
    {"ReportYear": 2021, "Documents": [
        {"DocumentCategory": "presentation", "DocumentFileType": "PDF", "DocumentTitle": "Earnings Presentation",
         "DocumentPath": "https://s27.q4cdn.com/1/files/old.pdf"}]},
]}

AMD_PAGE = """
<a href="https://d1io3yog0oux5.cloudfront.net/_x/amd/db/841/9247/presentation/AMD_Q3_2026_Earnings_Slides_FINAL.pdf">Slide Presentation PDF</a>
<a href="https://d1io3yog0oux5.cloudfront.net/_x/amd/db/841/9247/webcast_transcript/AMD_Q3_2026_Earnings_Call.pdf">Transcript PDF</a>
<a href="https://d1io3yog0oux5.cloudfront.net/_x/amd/db/841/9247/financial_tables_pdf/Q3_2026_Tables.pdf">Financial Tables PDF</a>
<a href="/presentation/AMD+Q1%2726+Earnings+Slides+Final.pdf">Slide Presentation PDF</a>
"""


def test_q4_feed_keeps_only_recent_presentation_pdfs():
    urls = [u for u, _, _ in dc.from_q4(Q4, 2023)]
    assert urls == ["https://s27.q4cdn.com/1/files/Q3_26-Earnings-Deck.pdf",
                    "https://s21.q4cdn.com/2/files/Earnings-Presentation-Q3-2026.pdf"]


def test_listing_page_with_company_pattern():
    found = dc.from_page(AMD_PAGE, "https://ir.amd.com/financial-information/financial-results", "/presentation/")
    assert [u.rsplit("/", 1)[-1] for u, _ in found] == ["AMD_Q3_2026_Earnings_Slides_FINAL.pdf", "AMD+Q1%2726+Earnings+Slides+Final.pdf"]
    assert found[1][0].startswith("https://ir.amd.com/presentation/")


def test_listing_page_default_words_skip_transcripts():
    html = '<a href="/a/q3-investor-presentation.pdf">Q3</a><a href="/a/q3.pdf">Q3 slides</a><a href="/a/q3-transcript-slides.pdf">x</a><a href="/a/deck.html">deck</a>'
    assert [u for u, _ in dc.from_page(html, "https://ir.example.com/")] == [
        "https://ir.example.com/a/q3-investor-presentation.pdf", "https://ir.example.com/a/q3.pdf"]


def test_file_names_match_the_original():
    assert dc.file_name("https://x.net/presentation/AMD+Q1%2726+Earnings+Slides+Final.pdf") == "AMD Q1'26 Earnings Slides Final.pdf"
    assert dc.file_name("https://x.net/files/NVDA-F3Q27-Quarterly-Presentation.pdf") == "NVDA-F3Q27-Quarterly-Presentation.pdf"
    assert dc.file_name("https://x.net/get?id=1") == "get.pdf"


class FakeHttp:
    def __init__(self, files):
        self.files, self.asked = files, []

    def get(self, url, **_):
        self.asked.append(url)
        return FakeResponse(self.files[url])


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def raise_for_status(self):
        pass

    def iter_content(self, _size):
        yield self.data


def test_collect_downloads_once_and_skips_copies(tmp_path, monkeypatch):
    monkeypatch.setattr(dc, "PAUSE_SECONDS", 0)
    folder = tmp_path / "AMD"
    folder.mkdir()
    (folder / "AMD Q1'26 Earnings Slides (saved by hand).pdf").write_bytes(PDF + b" q1")
    found = [("https://cdn/AMD_Q3.pdf", ""), ("https://cdn/AMD+Q1%2726.pdf", ""), ("https://cdn/not.pdf", "")]
    monkeypatch.setattr(dc, "find", lambda *_: (found, "listing page"))
    http = FakeHttp({"https://cdn/AMD_Q3.pdf": PDF + b" q3", "https://cdn/AMD+Q1%2726.pdf": PDF + b" q1",
                     "https://cdn/not.pdf": b"<html>login</html>"})

    result = dc.collect("AMD", {"ir": "x"}, http, 2023, tmp_path, dry_run=False)
    assert result["downloaded"] == ["AMD_Q3.pdf"]
    assert result["failed"] == ["not.pdf: not a PDF"]
    assert sorted(p.name for p in folder.glob("*.pdf")) == ["AMD Q1'26 Earnings Slides (saved by hand).pdf", "AMD_Q3.pdf"]
    manifest = json.loads((folder / dc.MANIFEST).read_text())
    assert {e["url"] for e in manifest.values()} == {"https://cdn/AMD_Q3.pdf", "https://cdn/AMD+Q1%2726.pdf"}

    http.asked.clear()
    again = dc.collect("AMD", {"ir": "x"}, http, 2023, tmp_path, dry_run=False)
    assert again["downloaded"] == [] and http.asked == ["https://cdn/not.pdf"]
