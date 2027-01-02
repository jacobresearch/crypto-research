"""Capacity: how much room the research pipeline has, for the terminal's Health page.

- disk: free space on the Mac, and the size of the big local folders (knowledge base PDFs,
  investor decks, transcripts);
- database: the Railway database's size, and the stored text by kind of document;
- queues: what each pipeline still has to read, and what screening skipped this week;
- models: calls a day to Claude, Codex and the local model, and Codex's daily cap.

Read-only: nothing here changes data.
"""
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = {
    "Knowledge base PDFs": ROOT / "data" / "knowledge_base",
    "Investor presentations": ROOT / "data" / "investor_pdfs",
    "Report PDFs": ROOT / "data" / "reports",
    "Podcast transcripts": ROOT.parent / "pipeline" / "transcripts",
    "Podcast audio (deleted after transcription)": ROOT.parent / "pipeline" / "audio",
}
GB = 1024 ** 3


def folder_size(path: Path) -> int:
    total = 0
    for dirpath, _, files in os.walk(path):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(dirpath, name))
            except OSError:
                pass
    return total


def disk() -> dict:
    usage = shutil.disk_usage(ROOT)
    return {"free_gb": round(usage.free / GB, 1), "total_gb": round(usage.total / GB, 1),
            "folders": {name: round(folder_size(p) / GB, 2) for name, p in FOLDERS.items() if p.exists()}}


def database(conn) -> dict:
    with conn.cursor() as cur:
        cur.execute("SELECT pg_database_size(current_database());")
        size = cur.fetchone()[0]
        cur.execute("""
            SELECT kind, COUNT(*), COALESCE(SUM(octet_length(text)), 0),
                   COUNT(*) FILTER (WHERE status IN ('new', 'transcribed') AND attempts < 3),
                   COUNT(*) FILTER (WHERE status = 'skipped' AND updated_at > NOW() - INTERVAL '7 days')
            FROM documents GROUP BY kind ORDER BY 3 DESC;
        """)
        kinds = [{"kind": k, "documents": n, "text_mb": round(t / 1024 ** 2, 1), "waiting": w, "skipped_week": sk}
                 for k, n, t, w, sk in cur.fetchall()]
    return {"size_gb": round(size / GB, 2), "kinds": kinds}


def models(days: int = 7) -> dict:
    from app.llm import CODEX_DAILY_CALL_CAP, GEMINI_DAILY_CALL_CAP, calls_by_day
    usage = calls_by_day()
    recent = sorted(usage)[-days:]
    return {"days": [{"date": d, **usage[d]} for d in reversed(recent)], "codex_cap": CODEX_DAILY_CALL_CAP, "gemini_cap": GEMINI_DAILY_CALL_CAP}
