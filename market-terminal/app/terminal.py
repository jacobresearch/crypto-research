"""The private research terminal: briefing, approval queue, calendar and system health.

    ./venv/bin/uvicorn app.terminal:app --host <tailscale ip> --port 8787

Runs only on the Mac mini, started by launchd (net.jacobjoseph.terminal) and
bound to the Mac's Tailscale address, so it is reachable from the user's own
devices on the tailnet (such as the Galaxy Tab) and not from the local network
or the internet. It is not part of the public API on Railway.

Every form carries a token made when the server starts, so another website
cannot submit actions to it.
"""
import html
import json
import secrets
import threading
from contextlib import contextmanager
from datetime import date, timedelta

import markdown
import psycopg2
from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

from app import drafts
from app.ingestion.agentic import connect
from app.run import supersedes, unrecorded_runs

app = FastAPI(title="Research terminal", docs_url=None, redoc_url=None, openapi_url=None)
FORM_TOKEN = secrets.token_urlsafe(24)

KIND_NAMES = {"article": "Article", "briefing": "Daily briefing", "newsletter": "Newsletter", "chart_idea": "Chart idea",
              "substack_post": "Substack article", "x_thread": "X thread",
              "report": "Monthly report", "podcast_script": "Podcast script", "video_script": "Video script"}

STYLE = """
:root { --navy:#14213d; --cream:#f7f3ea; --ink:#1d1d1d; --ink3:#6b6b6b; --line:#ddd5c4; --accent:#9b2c2c; --ok:#2f6b3a; }
* { box-sizing:border-box; }
body { margin:0; font:16px/1.55 -apple-system, "Inter", system-ui, sans-serif; background:var(--cream); color:var(--ink); }
header { background:var(--navy); color:var(--cream); padding:14px 20px; display:flex; gap:22px; align-items:center; flex-wrap:wrap; }
header b { font-family: Georgia, serif; font-size:19px; font-weight:normal; margin-right:10px; }
header a { color:var(--cream); text-decoration:none; opacity:.85; } header a:hover { opacity:1; }
main { max-width:900px; margin:0 auto; padding:24px 20px 80px; }
h1, h2 { font-family: Georgia, serif; font-weight:normal; } h1 { font-size:28px; } h2 { font-size:21px; margin-top:32px; }
.card { background:#fff; border:1px solid var(--line); padding:16px 18px; margin:12px 0; }
.meta { color:var(--ink3); font-size:13px; }
.pill { display:inline-block; font-size:12px; padding:1px 8px; border:1px solid var(--line); border-radius:10px; margin-right:6px; }
.pill.draft { border-color:#c9a227; } .pill.approved, .pill.scheduled { border-color:var(--ok); color:var(--ok); }
.pill.rejected { border-color:var(--accent); color:var(--accent); } .pill.failed { border-color:var(--accent); color:var(--accent); }
textarea, input[type=text], input[type=date] { width:100%; font:15px/1.5 ui-monospace, Menlo, monospace; padding:10px; border:1px solid var(--line); background:#fff; }
textarea { min-height:420px; }
button { font:15px inherit; padding:9px 16px; margin:8px 8px 0 0; border:1px solid var(--navy); background:var(--navy); color:var(--cream); cursor:pointer; }
button.secondary { background:#fff; color:var(--navy); } button.reject { background:#fff; color:var(--accent); border-color:var(--accent); }
table { width:100%; border-collapse:collapse; font-size:14px; } td, th { text-align:left; padding:6px 8px; border-bottom:1px solid var(--line); vertical-align:top; }
a { color:var(--navy); }
.body h1 { font-size:22px; } .body h2 { font-size:18px; }
"""

_schema_lock = threading.Lock()
_schema_ready = False


def ensure_schema_once(conn) -> None:
    """Sets the drafts table up on the first page load only; pages can load at the same time."""
    global _schema_ready
    with _schema_lock:
        if not _schema_ready:
            drafts.ensure_schema(conn)
            _schema_ready = True


@contextmanager
def db():
    conn = connect(waits=())  # a page should fail at once, not wait through retries
    try:
        ensure_schema_once(conn)
        yield conn
    finally:
        conn.close()


def page(title: str, content: str) -> HTMLResponse:
    nav = "".join(f'<a href="{href}">{name}</a>' for href, name in (
        ("/", "Briefing"), ("/research", "Research"), ("/queue", "Queue"), ("/calendar", "Calendar"), ("/alerts", "Alerts"),
        ("/data", "Data"), ("/health", "Health")))
    return HTMLResponse(f"""<!doctype html><html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)} · Terminal</title>
<style>{STYLE}</style></head><body><header><b>Research terminal</b>{nav}</header>
<p style="margin:0;padding:6px 20px;background:#efe7d6;font-size:13px">Nothing is posted automatically. Drafts go nowhere until you approve them, and you post approved Substack articles and X threads yourself.</p>
<main>{content}</main>
<script>function selectBox(id){{var r=document.createRange();r.selectNodeContents(document.getElementById(id));var s=window.getSelection();s.removeAllRanges();s.addRange(r);}}</script>
</body></html>""")


def md(text: str) -> str:
    # Agents' text is rendered as Markdown with raw HTML escaped first.
    return markdown.markdown(html.escape(text or ""), extensions=["tables", "sane_lists"])


def check_token(token: str) -> None:
    if not secrets.compare_digest(token or "", FORM_TOKEN):
        raise HTTPException(status_code=403, detail="Form expired; reload the page.")


def hidden_token() -> str:
    return f'<input type="hidden" name="token" value="{FORM_TOKEN}">'


@app.get("/", response_class=HTMLResponse)
def briefing():
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass('briefings');")
        row = None
        if cur.fetchone()[0]:
            cur.execute("SELECT briefing_date, markdown, provider, model FROM briefings ORDER BY briefing_date DESC LIMIT 1;")
            row = cur.fetchone()
        cur.execute("SELECT count(*) FROM drafts WHERE status = 'draft';")
        waiting = cur.fetchone()[0]
        cur.execute("SELECT id, status FROM drafts WHERE kind = 'briefing' ORDER BY metadata->>'briefing_date' DESC LIMIT 1;")
        public = cur.fetchone()
    queue = f'<p class="card"><a href="/queue">{waiting} draft{"s" if waiting != 1 else ""} waiting for review</a></p>' if waiting else ""
    if public:
        queue += (f'<p class="card"><span class="pill {public[1]}">{public[1]}</span>'
                  f'<a href="/draft/{public[0]}">Website version of the latest briefing</a></p>')
    if not row:
        return page("Briefing", queue + "<p>No briefing yet.</p>")
    return page("Briefing", f'{queue}<div class="body">{md(row[1])}</div>')


@app.get("/queue", response_class=HTMLResponse)
def queue(show: str = "draft"):
    status = show if show in drafts.STATUSES else "draft"
    with db() as conn, conn.cursor() as cur:
        cur.execute("""SELECT id, kind, title, status, written_by, created_at, scheduled_for, channel, parent_id
                       FROM drafts WHERE status = %s ORDER BY created_at DESC LIMIT 100;""", (status,))
        rows = cur.fetchall()
    tabs = " · ".join(f'<a href="/queue?show={s}">{s}</a>' if s != status else f"<b>{s}</b>" for s in drafts.STATUSES)
    items = "".join(f"""<div class="card"><span class="pill {s}">{s}</span><span class="pill">{KIND_NAMES[k]}</span>
        <a href="/draft/{i}"><b>{html.escape(t)}</b></a>
        <div class="meta">Written by {html.escape(w or "unknown")}, {c:%d %b %H:%M}{f" · {html.escape(ch)}" if ch else ""}{f" · for {sf:%a %d %b}" if sf else ""}{f" · from draft {p}" if p else ""}</div></div>"""
                    for i, k, t, s, w, c, sf, ch, p in rows)
    return page("Queue", f"<h1>Queue</h1><p class='meta'>{tabs}</p>{items or '<p>Nothing here.</p>'}")


@app.get("/draft/{draft_id}", response_class=HTMLResponse)
def show_draft(draft_id: int):
    with db() as conn, conn.cursor() as cur:
        cur.execute("""SELECT kind, title, body, sources, status, written_by, review_note, channel, scheduled_for, created_at, metadata
                       FROM drafts WHERE id = %s;""", (draft_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404)
        cur.execute("SELECT id, kind, status FROM drafts WHERE parent_id = %s ORDER BY id;", (draft_id,))
        children = cur.fetchall()
    kind, title, body, sources, status, written_by, note, channel, scheduled, created, meta = row
    def source_item(s: dict) -> str:
        link = f' — <a href="{html.escape(s["url"])}">link</a>' if s.get("url") else ""
        return f'<li>{html.escape(s.get("title") or s.get("id", ""))}{link}</li>'

    source_list = "".join(source_item(s) for s in sources)
    child_list = "".join(f'<li><a href="/draft/{c}">{KIND_NAMES[k]}</a> <span class="pill {s}">{s}</span></li>' for c, k, s in children)
    flagged = meta.get("flagged") or []
    checks = ("<div class='card' style='border-color:#c9a227'><b>Check these numbers:</b> none of the sources contains them."
              f"<ul>{''.join(f'<li>{html.escape(f)}</li>' for f in flagged)}</ul></div>") if flagged else ""
    actions = ""
    if status in ("draft", "approved", "scheduled"):
        default_day = scheduled or date.today() + timedelta(days=1)
        actions = f"""<form method="post" action="/draft/{draft_id}/decide">{hidden_token()}
          <label class="meta">Note (optional)</label><input type="text" name="note" value="{html.escape(note or '')}">
          <label class="meta">Publish on</label><input type="date" name="day" value="{default_day}">
          <button name="decision" value="approved">Approve</button>
          <button name="decision" value="rejected" class="reject">Reject</button>
          {"<button name='decision' value='published' class='secondary'>Mark as posted</button>" if status != "draft" and kind in ("substack_post", "x_thread") else ""}
        </form>"""
    publish_form = ""
    if status == "approved" and kind in ("article", "newsletter", "report", "briefing"):
        publish_form = f"""<form method="post" action="/draft/{draft_id}/publish" class="card">{hidden_token()}
          <b>Publish to website</b><p class="meta">Commits this piece to the website's {"Daily briefing" if kind == "briefing" else "Research"} section and pushes it; Vercel deploys it in a few minutes.</p>
          <label><input type="checkbox" name="confirm" value="yes" required> I have read it and want it published</label><br>
          <button>Publish to website</button></form>"""
    if status == "published" and meta.get("url"):
        publish_form = f'<p class="card">Published: <a href="{html.escape(meta["url"])}">{html.escape(meta["url"])}</a></p>'
    if kind == "substack_post" and status in ("approved", "scheduled"):
        publish_form += f"""<div class="card"><b>Copy for Substack</b>
          <p class="meta">Approved. Select the article below, copy it and paste it into a new Substack post. Then click Mark as posted.</p>
          <button type="button" class="secondary" onclick="selectBox('copy-{draft_id}')">Select article</button>
          <div id="copy-{draft_id}" class="body" style="border:1px dashed var(--line);padding:12px;margin-top:10px">
            <h1>{html.escape(title)}</h1>{md(body)}</div></div>"""
    if kind == "x_thread" and status in ("approved", "scheduled"):
        posts = meta.get("posts") or [body]
        boxes = "".join(f"""<div style="margin:10px 0"><span class="meta">Post {n} of {len(posts)} ({len(p)} characters)</span>
            <button type="button" class="secondary" onclick="selectBox('x-{draft_id}-{n}')">Select</button>
            <div id="x-{draft_id}-{n}" style="border:1px dashed var(--line);padding:8px;white-space:pre-wrap">{html.escape(p)}</div></div>"""
                        for n, p in enumerate(posts, 1))
        publish_form += f"""<div class="card"><b>Copy for X</b><p class="meta">Approved. Post these yourself, in order, then click Mark as posted.</p>{boxes}</div>"""
    if kind == "podcast_script" and status in ("approved", "scheduled", "published"):
        if meta.get("audio_file"):
            publish_form += f"""<div class="card"><b>Audio</b> (narrated on this Mac; not published anywhere)<br>
              <audio controls preload="none" src="/audio/{draft_id}" style="width:100%;margin-top:8px"></audio></div>"""
        publish_form += f"""<form method="post" action="/draft/{draft_id}/render" class="card">{hidden_token()}
          <b>Render audio</b><p class="meta">Narrates the approved script with the Mac's British English voice. The file stays on the Mac. Takes about a minute.</p>
          <button>{"Render again" if meta.get("audio_file") else "Render audio"}</button></form>"""
    if meta.get("publish_error"):
        publish_form += f"<p class='card' style='border-color:#9b2c2c'>Last publish attempt failed: {html.escape(meta['publish_error'])}</p>"
    editor = f"""<h2>Edit</h2><form method="post" action="/draft/{draft_id}/edit">{hidden_token()}
        <input type="text" name="title" value="{html.escape(title)}"><textarea name="body">{html.escape(body)}</textarea>
        <button class="secondary">Save changes</button></form>""" if status in ("draft", "approved") else ""
    return page(title, f"""<p class="meta"><a href="/queue">← Queue</a></p>
      <span class="pill {status}">{status}</span><span class="pill">{KIND_NAMES[kind]}</span>
      <h1>{html.escape(title)}</h1>
      <p class="meta">Written by {html.escape(written_by or "unknown")}, {created:%d %B %Y %H:%M}{f" · {html.escape(channel)}" if channel else ""}{" · edited by you" if meta.get("edited_by_user") else ""}</p>
      {checks}{actions}{publish_form}<div class="card body">{md(body)}</div>
      {f"<h2>Sources</h2><ol>{source_list}</ol>" if source_list else ""}
      {f"<h2>Posts from this draft</h2><ul>{child_list}</ul>" if child_list else ""}{editor}""")


@app.post("/draft/{draft_id}/decide")
def decide(draft_id: int, decision: str = Form(...), token: str = Form(""), note: str = Form(""), day: str = Form("")):
    check_token(token)
    if decision not in ("approved", "rejected", "published"):
        raise HTTPException(400)
    scheduled = date.fromisoformat(day) if day else None
    with db() as conn:
        # Social posts for an approved article or newsletter are drafted by app.distribution
        # on its next run, so approving never waits on a model.
        drafts.set_status(conn, draft_id, decision, note or None, scheduled if decision == "approved" else None)
    return RedirectResponse(f"/draft/{draft_id}", status_code=303)


@app.post("/draft/{draft_id}/publish")
def publish_draft(draft_id: int, token: str = Form(""), confirm: str = Form("")):
    check_token(token)
    if confirm != "yes":
        raise HTTPException(400, "Tick the box to confirm.")
    from app.publish import publish
    with db() as conn:
        try:
            publish(conn, draft_id)
        except Exception as exc:  # noqa: BLE001 - shown on the draft, so the user can try again
            conn.rollback()
            with conn.cursor() as cur:
                cur.execute("UPDATE drafts SET metadata = metadata || %s WHERE id = %s;",
                            (json.dumps({"publish_error": str(exc)[:300]}), draft_id))
            conn.commit()
    return RedirectResponse(f"/draft/{draft_id}", status_code=303)


@app.post("/draft/{draft_id}/render")
def render(draft_id: int, token: str = Form("")):
    check_token(token)
    from app.production import render_audio
    with db() as conn:
        try:
            render_audio(conn, draft_id)
        except Exception as exc:  # noqa: BLE001 - shown on the draft
            conn.rollback()
            with conn.cursor() as cur:
                cur.execute("UPDATE drafts SET metadata = metadata || %s WHERE id = %s;",
                            (json.dumps({"publish_error": f"audio: {str(exc)[:250]}"}), draft_id))
            conn.commit()
    return RedirectResponse(f"/draft/{draft_id}", status_code=303)


@app.get("/audio/{draft_id}")
def audio(draft_id: int):
    from fastapi.responses import FileResponse
    from app.production import AUDIO_DIR
    path = AUDIO_DIR / f"{draft_id}.mp3"
    if not path.exists():
        raise HTTPException(404)
    return FileResponse(path, media_type="audio/mpeg")


@app.post("/draft/{draft_id}/edit")
def edit(draft_id: int, title: str = Form(...), body: str = Form(...), token: str = Form("")):
    check_token(token)
    with db() as conn:
        drafts.update_body(conn, draft_id, title.strip(), body.replace("\r\n", "\n"))
    return RedirectResponse(f"/draft/{draft_id}", status_code=303)


@app.get("/research", response_class=HTMLResponse)
def research():
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass('research_memos'), to_regclass('hypotheses');")
        if not all(cur.fetchone()):
            return page("Research", "<h1>Research</h1><p>No research memo yet. The Chief Research Agent writes one each Sunday.</p>")
        cur.execute("SELECT memo_date, markdown, written_by FROM research_memos ORDER BY memo_date DESC LIMIT 1;")
        memo = cur.fetchone()
        cur.execute("""SELECT id, statement, status, suggested_status, confidence, priority, jsonb_array_length(evidence)
                       FROM hypotheses ORDER BY status <> 'open', priority, id;""")
        rows = cur.fetchall()
    items = "".join(f"""<div class="card"><span class="pill {'approved' if st == 'supported' else 'rejected' if st == 'refuted' else 'draft' if st == 'open' else ''}">{st}</span>
        <span class="pill">priority {pr}</span><span class="pill">confidence {cf}</span>{f'<span class="pill draft">suggested: {sg}</span>' if sg else ''}
        <a href="/hypothesis/{i}"><b>{html.escape(t)}</b></a><div class="meta">{n} evidence entries</div></div>""" for i, t, st, sg, cf, pr, n in rows)
    memo_html = f'<div class="card body">{md(memo[1])}</div><p class="meta">Written by {html.escape(memo[2])}</p>' if memo else ""
    return page("Research", f"<h1>Research</h1><h2>Hypotheses</h2><p class='meta'>The agent proposes and gathers evidence; you decide.</p>"
                f"{items or '<p>None yet.</p>'}<h2>Latest memo</h2>{memo_html}")


@app.get("/hypothesis/{hypothesis_id}", response_class=HTMLResponse)
def hypothesis(hypothesis_id: int):
    with db() as conn, conn.cursor() as cur:
        cur.execute("""SELECT statement, status, suggested_status, confidence, priority, test, data_needed, evidence, created_at
                       FROM hypotheses WHERE id = %s;""", (hypothesis_id,))
        row = cur.fetchone()
    if not row:
        raise HTTPException(404)
    statement, status, suggested, confidence, priority, test, data_needed, evidence, created = row

    def entry(e: dict) -> str:
        links = "; ".join(f'<a href="{html.escape(s["url"])}">{html.escape(s["title"])}</a>' if s.get("url") else html.escape(s["title"])
                          for s in e.get("sources", []))
        return f"<li><b>{e['direction']}</b> ({e['date']}): {html.escape(e['text'])} <span class='meta'>{links}</span></li>"

    log = "".join(entry(e) for e in reversed(evidence))
    buttons = "".join(f"<button name='status' value='{v}' class='{'reject' if v == 'refuted' else 'secondary' if v in ('open', 'retired') else ''}'>{label}</button>"
                      for v, label in (("supported", "Mark supported"), ("refuted", "Mark refuted"), ("retired", "Retire"), ("open", "Keep open")) if v != status)
    return page("Hypothesis", f"""<p class="meta"><a href="/research">← Research</a></p>
      <span class="pill">{status}</span><span class="pill">confidence {confidence}</span><span class="pill">priority {priority}</span>
      {f'<span class="pill draft">agent suggests: {suggested}</span>' if suggested else ''}
      <h1>{html.escape(statement)}</h1><p class="meta">Opened {created:%d %B %Y}</p>
      <div class="card"><b>Test:</b> {html.escape(test or '')}<br><b>Data needed:</b> {html.escape(data_needed or '')}</div>
      <form method="post" action="/hypothesis/{hypothesis_id}/decide">{hidden_token()}{buttons}</form>
      <h2>Evidence</h2><ol>{log}</ol>""")


@app.post("/hypothesis/{hypothesis_id}/decide")
def decide_hypothesis(hypothesis_id: int, status: str = Form(...), token: str = Form("")):
    check_token(token)
    if status not in ("open", "supported", "refuted", "retired"):
        raise HTTPException(400)
    with db() as conn, conn.cursor() as cur:
        cur.execute("UPDATE hypotheses SET status = %s, suggested_status = NULL, decided_at = NOW() WHERE id = %s;", (status, hypothesis_id))
        conn.commit()
    return RedirectResponse(f"/hypothesis/{hypothesis_id}", status_code=303)


@app.get("/calendar", response_class=HTMLResponse)
def calendar():
    with db() as conn, conn.cursor() as cur:
        cur.execute("""SELECT id, kind, title, status, channel, scheduled_for FROM drafts
                       WHERE status IN ('approved', 'scheduled', 'published') AND scheduled_for >= CURRENT_DATE - 7
                       ORDER BY scheduled_for, id;""")
        rows = cur.fetchall()
    body = "".join(f"<tr><td>{sf:%a %d %b}</td><td>{KIND_NAMES[k]}</td><td>{html.escape(ch or '')}</td>"
                   f"<td><a href='/draft/{i}'>{html.escape(t)}</a></td><td><span class='pill {s}'>{s}</span></td></tr>"
                   for i, k, t, s, ch, sf in rows if sf)
    return page("Calendar", f"<h1>Publishing calendar</h1><table><tr><th>Date</th><th>Kind</th><th>Channel</th><th>Title</th><th>Status</th></tr>{body}</table>"
                if body else "<h1>Publishing calendar</h1><p>Nothing scheduled. Approved drafts appear here on their publishing date.</p>")


@app.get("/alerts", response_class=HTMLResponse)
def alerts():
    with db() as conn, conn.cursor() as cur:
        cur.execute("""SELECT published_at, source, title, url, metadata->>'why', metadata ? 'alerted_at'
                       FROM documents WHERE kind = 'news_article' AND (metadata->>'alert_confirmed')::boolean
                       ORDER BY published_at DESC LIMIT 50;""")
        rows = cur.fetchall()
    items = "".join(f"<div class='card'><a href='{html.escape(u)}'><b>{html.escape(t)}</b></a>"
                    f"<div class='meta'>{html.escape(s)}, {p:%d %b %H:%M}{' · notified' if n else ''}</div><p>{html.escape(w or '')}</p></div>"
                    for p, s, t, u, w, n in rows)
    return page("Alerts", f"<h1>Priority alerts</h1>{items or '<p>None yet.</p>'}")


@app.get("/health", response_class=HTMLResponse)
def health():
    latest, down = {}, ""
    try:
        with db() as conn, conn.cursor() as cur:
            cur.execute("""SELECT DISTINCT ON (agent) agent, id, host, started_at, status, error
                           FROM agent_runs ORDER BY agent, started_at DESC;""")
            latest = {agent: rest for agent, *rest in cur.fetchall()}
    except psycopg2.OperationalError as exc:
        down = (f"<div class='card'><span class='pill failed'>failed</span>The database cannot be reached, so only runs "
                f"kept on this Mac are shown.<p class='meta'>{html.escape(str(exc).strip()[:300])}</p></div>")
    for agent, run in unrecorded_runs().items():
        row_id, _, row_started = latest[agent][:3] if agent in latest else (None, None, None)
        if supersedes(run, row_id, row_started):
            latest[agent] = [run["run_id"], run["host"], run["started_at"], run["status"], run["error"]]
    rows = sorted(((agent, *rest[1:]) for agent, rest in latest.items()), key=lambda r: (r[3] != "failed", r[0]))
    body = "".join(f"<tr><td>{html.escape(a)}</td><td><span class='pill {s}'>{s}</span></td><td>{st:%d %b %H:%M}</td>"
                   f"<td>{html.escape(h)}</td><td class='meta'>{html.escape((e or '').strip().splitlines()[-1][:160] if e else '')}</td></tr>"
                   for a, h, st, s, e in rows)
    backfill = ""
    if not down:
        try:
            from app import backfill as bf
            with db() as conn:
                progress = bf.status(conn)
            cells = "".join(f"<tr><td>{html.escape(r['name'])}</td><td>{r['summarised']}</td><td>{r['waiting']}</td>"
                            f"<td>{r['failed']}</td><td>{r['reached']:%d %b %Y}</td></tr>" if r["reached"] else
                            f"<tr><td>{html.escape(r['name'])}</td><td>{r['summarised']}</td><td>{r['waiting']}</td>"
                            f"<td>{r['failed']}</td><td class='meta'>not started</td></tr>" for r in progress)
            backfill = (f"<h2>Backfill</h2><p class='meta'>Older podcasts, posts and reports, worked through each night "
                        f"from 22:00, newest first.</p><table><tr><th>Source</th><th>Summarised</th><th>Waiting</th>"
                        f"<th>Failed</th><th>Back to</th></tr>{cells}</table>")
        except Exception as exc:  # noqa: BLE001 - the health table must still show
            backfill = f"<p class='meta'>Backfill progress unavailable: {html.escape(str(exc)[:160])}</p>"
    return page("Health", f"<h1>System health</h1><p class='meta'>The latest run of each agent and import.</p>{down}"
                f"<table><tr><th>Agent</th><th>Status</th><th>Last run</th><th>Where</th><th>Error</th></tr>{body}</table>"
                f"{backfill}{capacity_html(not down)}")


def capacity_html(database_up: bool) -> str:
    """Disk, database, queues and model calls: room left and what is using it."""
    from app import capacity
    esc = html.escape
    parts = ["<h2>Capacity</h2>"]
    try:
        d = capacity.disk()
        low = " <span class='pill failed'>low</span>" if d["free_gb"] < 50 else ""
        rows = "".join(f"<tr><td>{esc(n)}</td><td>{gb} GB</td></tr>" for n, gb in d["folders"].items())
        parts.append(f"<p class='meta'>Mac: {d['free_gb']} GB free of {d['total_gb']} GB{low}</p>"
                     f"<table><tr><th>Folder</th><th>Size</th></tr>{rows}</table>")
    except Exception as exc:  # noqa: BLE001
        parts.append(f"<p class='meta'>Disk figures unavailable: {esc(str(exc)[:160])}</p>")
    if database_up:
        try:
            with db() as conn:
                dbi = capacity.database(conn)
            rows = "".join(f"<tr><td>{esc(k['kind'])}</td><td>{k['documents']:,}</td><td>{k['text_mb']} MB</td>"
                           f"<td>{k['waiting']:,}</td><td>{k['skipped_week']:,}</td></tr>" for k in dbi["kinds"])
            parts.append(f"<p class='meta'>Database: {dbi['size_gb']} GB in all.</p><table><tr><th>Kind</th><th>Documents</th>"
                         f"<th>Stored text</th><th>Waiting</th><th>Skipped this week</th></tr>{rows}</table>")
        except Exception as exc:  # noqa: BLE001
            parts.append(f"<p class='meta'>Database figures unavailable: {esc(str(exc)[:160])}</p>")
    m = capacity.models()
    rows = "".join(f"<tr><td>{day['date']}</td><td>{day.get('claude', 0)}</td><td>{day.get('codex', 0)} of {m['codex_cap']}</td>"
                   f"<td>{day.get('gemini', 0)} of {m['gemini_cap']}</td><td>{day.get('ollama', 0)}</td></tr>" for day in m["days"])
    parts.append("<p class='meta'>Model calls a day (successful ones). Codex and Gemini stop at their daily caps.</p>"
                 f"<table><tr><th>Day</th><th>Claude</th><th>Codex</th><th>Gemini</th><th>Local model</th></tr>{rows or '<tr><td colspan=5>None yet.</td></tr>'}</table>")
    return "".join(parts)


@app.get("/data", response_class=HTMLResponse)
def data_operations():
    """Company onboarding: coverage per company and the queue of figures to check."""
    from app import dashboard_updates, data_ops, decks
    from app.ingestion.agentic import latest_metadata
    with db() as conn:
        deck_meta = latest_metadata(conn, "company_deck_metrics")
        sec_meta = latest_metadata(conn, "company_sec_financials")
    view = data_ops.build(deck_meta, sec_meta, decks.load_config(), decks.DECKS_DIR)
    esc = lambda v: html.escape(str(v))  # noqa: E731
    gaps = lambda qs: esc(", ".join(qs[:6]) + (f" and {len(qs) - 6} more" if len(qs) > 6 else "")) if qs else "none"  # noqa: E731
    rows = "".join(
        f"<tr><td><b>{esc(r['ticker'])}</b> {esc(r['name'])}</td><td>{esc(r['status'])}</td>"
        f"<td>{r.get('documents', 0)} · {r.get('releases', 0)} releases</td><td>{r['deck_quarters']}</td><td>{r['sec_quarters']}</td>"
        f"<td>{r['sec_matched']} match · {r['sec_differences']} differ</td>"
        f"<td class='meta'>decks: {gaps(r['missing_deck'])}<br>SEC: {gaps(r['missing_sec'])}</td></tr>"
        for r in view["companies"])
    queue = "".join(
        f"<tr><td>{esc(e['type'])}</td><td>{esc(e['ticker'])}</td><td>{esc(e['quarter'] or '')}</td>"
        f"<td>{esc(e['detail'])}</td><td class='meta'>{esc(e['file'] or '')}</td></tr>"
        for e in view["exceptions"][:300])
    review = dashboard_updates.latest_review()
    quarterly = "".join(
        f"<tr><td><b>{esc(r['ticker'])}</b></td><td>{esc(r['end'])}</td><td>{esc(r['status'])}</td>"
        f"<td>{esc(r.get('reason') or json.dumps(r['values']) if 'values' in r or 'reason' in r else '')}</td>"
        f"<td>{'<a href=' + chr(34) + esc(r['url']) + chr(34) + '>document</a>' if r.get('url') else ''}</td></tr>"
        for r in (review or {}).get("sources", []))
    return page("Data", "<h1>Data operations</h1>"
                f"<p class='meta'>Coverage since {data_ops.COVERAGE_START}. Deck figures are quote-checked by the agent; "
                "the queue lists what needs a person.</p>"
                "<table><tr><th>Company</th><th>Status</th><th>Documents</th><th>Deck quarters</th><th>SEC quarters</th>"
                f"<th>Cross-check</th><th>Missing quarters</th></tr>{rows}</table>"
                f"<h2>Validation queue ({len(view['exceptions'])})</h2>"
                + (f"<table><tr><th>Type</th><th>Company</th><th>Quarter</th><th>Detail</th><th>File</th></tr>{queue}</table>"
                   if queue else "<p>Nothing to check.</p>")
                + "<h2>Energy and Space Economy quarterly figures</h2>"
                + (f"<p class='meta'>Checked {esc(review['checked'])}. New figures stay here until you approve them for the website.</p>"
                   f"<table><tr><th>Company</th><th>Quarter end</th><th>Status</th><th>Figures or reason</th><th>Source</th></tr>{quarterly}</table>"
                   if review else "<p>No check has run yet.</p>"))
