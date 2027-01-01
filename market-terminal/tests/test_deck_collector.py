import io
import json
import zipfile
from datetime import date

import requests

from app import deck_collector as dc

PDF = b"%PDF-1.7 fake deck"


def doc(category, title, path, kind="PDF"):
    return {"DocumentCategory": category, "DocumentFileType": kind, "DocumentTitle": title, "DocumentPath": path}


# Shapes copied from the live feeds on 1 January 2027
Q4 = {"GetFinancialReportListResult": [
    {"ReportYear": 2026, "ReportTitle": "Third Quarter 2026", "ReportSubType": "Third Quarter", "Documents": [
        doc("presentation", "Earnings Presentation", "https://cdn/coin/Q3_26-Earnings-Deck.pdf"),
        doc("transcript", "Earnings Presentation Transcript", "https://cdn/coin/Q3_26-Earnings-Presentation-Transcript.pdf"),
        doc("tenq", "10-Q", "https://cdn/coin/10Q.pdf"),
        doc("webcast", "Earnings Webcast", "https://www.youtube.com/live/x", None),
    ]},
    {"ReportYear": 2026, "ReportTitle": "Third Quarter 2026", "Documents": [  # Meta
        doc("Earnings Release", "Earnings Release", "https://cdn/meta/Meta-09-30-2026-Exhibit-99-1_FINAL.pdf"),
        doc("Financial Report", "Earnings Slides", "https://cdn/meta/Earnings-Presentation-Q3-2026.pdf"),
        doc("Financial Report", "Income Statement", "https://cdn/meta/PL.xlsx", "XLSX"),
        doc("Financial Report", "Earnings Call Transcript", "https://cdn/meta/META-Q3-2026-Earnings-Call-Transcript.pdf"),
    ]},
    {"ReportYear": 2024, "ReportTitle": "Second Quarter 2024", "Documents": [  # an Alphabet quarter with no slides
        doc("news", "Earnings Release", "https://cdn/goog/2024q2-alphabet-earnings-release.pdf"),
        doc("tenq", "PDF", "https://cdn/goog/GOOG-10-Q-Q2-2024.pdf"),
    ]},
    {"ReportYear": 2026, "ReportTitle": "2026 Annual Report", "ReportSubType": "Annual Report", "Documents": [
        doc("shareholders", "2025 Letter to Shareholders", "https://cdn/amzn/2025-Shareholder-Letter-Final.pdf")]},
    {"ReportYear": 2021, "ReportTitle": "First Quarter 2021", "Documents": [
        doc("presentation", "Earnings Presentation", "https://cdn/coin/old.pdf")]},
]}


def test_q4_feed_takes_decks_and_falls_back_to_the_release():
    assert dc.from_q4(Q4, 2023) == [
        ("https://cdn/coin/Q3_26-Earnings-Deck.pdf", "", "Third Quarter 2026"),
        ("https://cdn/meta/Earnings-Presentation-Q3-2026.pdf", "", "Third Quarter 2026"),
        ("https://cdn/goog/2024q2-alphabet-earnings-release.pdf", "", "Second Quarter 2024"),
    ]


def test_q4_feed_keeps_releases_and_transcripts_aside_when_asked():
    found = dc.from_q4(Q4, 2023, ["release", "transcript"])
    meta = [(u.rsplit("/", 1)[-1], sub) for u, sub, _ in found if "/meta/" in u]
    assert meta == [("Earnings-Presentation-Q3-2026.pdf", ""), ("Meta-09-30-2026-Exhibit-99-1_FINAL.pdf", "releases"),
                    ("META-Q3-2026-Earnings-Call-Transcript.pdf", "transcripts")]


def test_kinds():
    assert dc.kind_of("Shareholder Letter Q2-23-Shareholder-Letter.pdf") == "presentation"
    assert dc.kind_of("Prepared remarks Q1FY27-Prepared-Remarks.pdf", "remarks") is None
    assert dc.kind_of("Earnings Release (PDF) AMZN-Q3-2026-Earnings-Release.pdf", "news-pdf") == "release"
    assert dc.kind_of("Financial Statements FS.pdf") is None


AMD_PAGE = """
<a href="https://cdn/amd/db/841/9247/presentation/AMD_Q3_2026_Earnings_Slides_FINAL.pdf">Slide Presentation PDF</a>
<a href="https://cdn/amd/db/841/9247/webcast_transcript/AMD_Q3_2026_Earnings_Call.pdf">Transcript PDF</a>
<a href="https://cdn/amd/db/841/9247/financial_tables_pdf/Q3_2026_Tables.pdf">Financial Tables PDF</a>
<a href="/presentation/AMD+Q1%2726+Earnings+Slides+Final.pdf">Slide Presentation PDF</a>
"""

TSMC_PAGE = """
<a href="/english/encrypt/files/x/FS.pdf">Financial Statements</a>
<a href="/english/encrypt/files/x/3Q26%20Presentation%20%28E%29.pdf">Presentation Material</a>
<a href="/english/encrypt/files/x/3Q26%20ManagementReport.pdf">Management Report</a>
<a href="/english/encrypt/files/x/3Q26%20EarningsRelease.pdf">Earnings Release</a>
<a href="/english/encrypt/files/x/TSMC%203Q26%20Transcript.pdf">Earnings Conference Transcript</a>
"""


def test_listing_page_with_company_pattern():
    found = dc.from_page(AMD_PAGE, "https://ir.amd.com/financial-information/financial-results", "/presentation/")
    assert [u.rsplit("/", 1)[-1] for u, _, _ in found] == ["AMD_Q3_2026_Earnings_Slides_FINAL.pdf", "AMD+Q1%2726+Earnings+Slides+Final.pdf"]
    assert found[1][0].startswith("https://ir.amd.com/presentation/")


def test_quarter_page():
    found = dc.from_page(TSMC_PAGE, "https://investor.tsmc.com/english/quarterly-results/2026/q3", None, ["release"], "2026 Q3")
    assert [(dc.file_name(u), sub) for u, sub, _ in found] == [("3Q26 Presentation (E).pdf", ""), ("3Q26 EarningsRelease.pdf", "releases")]


def test_quarters_and_templates():
    assert dc.quarters(2026, date(2026, 8, 1)) == [(2026, 3), (2026, 2), (2026, 1)]
    urls = [u for u, _ in dc.template_urls("https://aka.ms/slidesfy{yy}q{quarter}", 2027, date(2027, 1, 1))]
    assert urls[:2] == ["https://aka.ms/slidesfy28q4", "https://aka.ms/slidesfy28q3"] and urls[-1] == "https://aka.ms/slidesfy27q1"


def test_file_names_match_the_original():
    assert dc.file_name("https://x.net/presentation/AMD+Q1%2726+Earnings+Slides+Final.pdf") == "AMD Q1'26 Earnings Slides Final.pdf"
    assert dc.file_name("https://cdn/microsoftcorp/SlidesFY27q1.pptx") == "SlidesFY27q1.pptx"
    assert dc.file_name("https://x.net/get?id=1") == "get.pdf"


class FakeHttp:
    def __init__(self, files):
        self.files, self.asked = files, []

    def get(self, url, **_):
        self.asked.append(url)
        return FakeResponse(*self.files[url]) if isinstance(self.files[url], tuple) else FakeResponse(self.files[url], url)


class FakeResponse:
    def __init__(self, data, url, status=200):
        self.data, self.url, self.status = data, url, status

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def raise_for_status(self):
        if self.status >= 400:
            raise requests.HTTPError(str(self.status))

    def iter_content(self, _size):
        yield self.data


def test_collect_downloads_once_and_skips_copies(tmp_path, monkeypatch):
    monkeypatch.setattr(dc, "PAUSE_SECONDS", 0)
    folder = tmp_path / "AMD"
    folder.mkdir()
    (folder / "AMD Q1'26 Earnings Slides (saved by hand).pdf").write_bytes(PDF + b" q1")
    found = [("https://cdn/AMD_Q3.pdf", "", "Q3 2026"), ("https://cdn/AMD+Q1%2726.pdf", "", "Q1 2026"),
             ("https://cdn/not.pdf", "", "Q2 2026"), ("https://cdn/call.pdf", "transcripts", "Q3 2026")]
    monkeypatch.setattr(dc, "find", lambda *_: (found, "listing page", False))
    http = FakeHttp({"https://cdn/AMD_Q3.pdf": PDF + b" q3", "https://cdn/AMD+Q1%2726.pdf": PDF + b" q1",
                     "https://cdn/not.pdf": b"<html>login</html>", "https://cdn/call.pdf": PDF + b" call"})

    result = dc.collect("AMD", {"ir": "x"}, http, 2023, tmp_path, dry_run=False)
    assert result["downloaded"] == ["AMD_Q3.pdf", "transcripts/call.pdf"]
    assert result["failed"] == ["not.pdf: not a PDF"]
    assert sorted(p.name for p in folder.glob("*.pdf")) == ["AMD Q1'26 Earnings Slides (saved by hand).pdf", "AMD_Q3.pdf"]
    assert (folder / "transcripts" / "call.pdf").exists()
    manifest = json.loads((folder / dc.MANIFEST).read_text())
    assert manifest["AMD_Q3.pdf"]["period"] == "Q3 2026"
    assert {e["url"] for e in manifest.values()} == {"https://cdn/AMD_Q3.pdf", "https://cdn/AMD+Q1%2726.pdf", "https://cdn/call.pdf"}

    http.asked.clear()
    again = dc.collect("AMD", {"ir": "x"}, http, 2023, tmp_path, dry_run=False)
    assert again["downloaded"] == [] and http.asked == ["https://cdn/not.pdf"]


def test_microsoft_slides_through_the_viewer(tmp_path, monkeypatch):
    monkeypatch.setattr(dc, "PAUSE_SECONDS", 0)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("ppt/slides/slide1.xml", "<a:p><a:t>FY27 Q1</a:t></a:p>")
    pptx = buffer.getvalue()
    viewer = "https://view.officeapps.live.com/op/view.aspx?src=https://cdn/microsoftcorp/SlidesFY27q1.pptx"
    older = "https://view.officeapps.live.com/op/view.aspx?src=https://cdn/microsoftcorp/SlidesFY26q2"
    found = [("https://aka.ms/slidesfy27q2", "", "2027 Q2"), ("https://aka.ms/slidesfy27q1", "", "2027 Q1"),
             ("https://aka.ms/slidesfy26q2", "", "2026 Q2")]
    monkeypatch.setattr(dc, "find", lambda *_: (found, "addresses by quarter", True))
    http = FakeHttp({"https://aka.ms/slidesfy27q2": (b"<html>not yet</html>", "https://www.microsoft.com/investor"),
                     "https://aka.ms/slidesfy27q1": (b"<html>viewer</html>", viewer),
                     "https://cdn/microsoftcorp/SlidesFY27q1.pptx": pptx,
                     "https://aka.ms/slidesfy26q2": (b"<html>viewer</html>", older),
                     "https://cdn/microsoftcorp/SlidesFY26q2": pptx.replace(b"FY27 Q1", b"FY26 Q2")})
    result = dc.collect("MSFT", {}, http, 2023, tmp_path, dry_run=False)
    assert result == {"found": 3, "how": "addresses by quarter", "downloaded": ["SlidesFY27q1.pptx", "SlidesFY26q2.pptx"], "failed": []}
    manifest = json.loads((tmp_path / "MSFT" / dc.MANIFEST).read_text())
    assert manifest["SlidesFY27q1.pptx"]["file_url"] == "https://cdn/microsoftcorp/SlidesFY27q1.pptx"
