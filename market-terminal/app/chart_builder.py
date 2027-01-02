"""The chart builder: approved chart ideas are built overnight by Codex, for Claude to review.

    python -m app.chart_builder               # run by pipeline/scripts/run_backfill.sh, after the company writer
    python -m app.chart_builder --status

Each run takes up to MAX_PER_RUN approved chart ideas (drafts of kind chart_idea, status approved)
not yet handed to the builder, oldest approval first. For each it:
1. makes a fresh git worktree on a branch chart/<draft id> from origin/main (~/Lab/crypto-charts),
   with the website's installed packages linked in;
2. asks Codex (else Antigravity, else Claude Code), with file editing allowed inside that worktree only, to add the chart to the
   dashboard the idea names, using data the site already has, and to run the typecheck. If the
   chart needs data the site doesn't collect yet, Codex builds nothing and writes
   CHART_REQUEST.md saying what data is needed and where it could come from;
3. commits and pushes the branch, and records on the draft (metadata.build) the branch, the
   outcome and the date.
Nothing reaches the live site from here: Claude's scheduled review checks each chart/* branch
(the diff, the typecheck, the data) and merges it, or reports what is missing.
"""
import argparse
import json
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Optional

from app import llm

REPO = Path(__file__).resolve().parents[2]
WORKTREE = Path.home() / "Lab" / "crypto-charts"
MAX_PER_RUN = 2
BUILD_TIMEOUT = 2400

TASK = """You are adding one chart to the Next.js website in this folder (website/), for jacobjoseph.net.

The chart idea, approved by the site's owner:
{idea}

Do this:
1. Read how existing dashboard charts are built (for example website/app/dashboards/_sectors/ and
   website/components/) and add this chart to the dashboard it names, in the same style and with the
   same kind of notes and source line as the charts next to it.
2. Use only data the site already has (the market-terminal API signals and the JSON files under
   website/lib). Never invent or interpolate figures, never hard-code numbers from memory.
3. If the chart needs data the site doesn't collect yet, build nothing. Instead write
   CHART_REQUEST.md at the top of this folder: what data is needed, likely public sources, and how
   the chart would then be made.
4. Run the website typecheck: cd website && npx tsc --noEmit -p . and fix any error you caused.
5. Keep changes small and focused. Don't touch other charts, pages, the sitemap or configuration.
No valuation, price targets or investment advice in any text. British English."""


def git(*args, cwd: Path = REPO) -> str:
    done = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=300)
    if done.returncode != 0:
        raise RuntimeError(f"git {args[0]}: {(done.stderr or done.stdout).strip()[-200:]}")
    return done.stdout.strip()


def waiting(conn, limit: int) -> list:
    with conn.cursor() as cur:
        cur.execute("""SELECT id, title, body FROM drafts
                       WHERE kind = 'chart_idea' AND status = 'approved' AND NOT (metadata ? 'build')
                       ORDER BY reviewed_at NULLS LAST, id LIMIT %s;""", (limit,))
        return cur.fetchall()


def record(conn, draft_id: int, build: dict) -> None:
    with conn.cursor() as cur:
        cur.execute("UPDATE drafts SET metadata = jsonb_set(metadata, '{build}', %s::jsonb), updated_at = NOW() WHERE id = %s;",
                    (json.dumps(build), draft_id))
    conn.commit()


def fresh_worktree(branch: str) -> Path:
    git("fetch", "origin", "main")
    if WORKTREE.exists():
        subprocess.run(["git", "worktree", "remove", "--force", str(WORKTREE)], cwd=str(REPO), capture_output=True)
        shutil.rmtree(WORKTREE, ignore_errors=True)
    git("worktree", "prune")
    git("worktree", "add", "-B", branch, str(WORKTREE), "origin/main")
    modules = REPO / "website/node_modules"
    if modules.exists() and not (WORKTREE / "website/node_modules").exists():
        (WORKTREE / "website/node_modules").symlink_to(modules)
    return WORKTREE


def codex_build(prompt: str, folder: Path) -> str:
    if not Path(llm.CODEX_BIN).exists():
        raise RuntimeError("Codex not found")
    if llm._codex_calls_today() >= llm.CODEX_DAILY_CALL_CAP:
        raise RuntimeError("Codex daily cap reached")
    done = subprocess.run([llm.CODEX_BIN, "exec", "--ephemeral", "--skip-git-repo-check", "--sandbox", "workspace-write",
                           "--color", "never", "-C", str(folder), "-"],
                          input=prompt, capture_output=True, text=True, timeout=BUILD_TIMEOUT, cwd=str(folder))
    llm._codex_calls_today(add=1)
    llm.record_call("codex")
    if done.returncode != 0:
        raise RuntimeError(((done.stderr or done.stdout).strip().splitlines() or ["Codex failed"])[-1][:200])
    return done.stdout[-2000:]


def public_part(body: str) -> str:
    """The idea without its "Why now" paragraph, which can draw on private material: what Gemini
    (public material only) is given."""
    return "\n\n".join(p for p in body.split("\n\n") if not p.startswith("**Why now:**"))


def build(prompt: str, folder: Path, public_prompt: str = "") -> str:
    """Who built it: Codex, else Antigravity, else Claude Code (file edits and the typecheck only).
    The local model can't build charts and never writes for the website."""
    errors = []
    for name, run in (("codex", lambda: codex_build(prompt, folder)),
                      ("gemini", lambda: llm.gemini_agent(public_prompt or prompt, str(folder), BUILD_TIMEOUT)),
                      ("claude", lambda: llm.claude_agent(prompt, str(folder), "Read,Edit,Write,Glob,Grep,Bash",
                                                          "Read,Edit,Write,Glob,Grep,Bash(npx tsc:*),Bash(cd website && npx tsc:*)",
                                                          BUILD_TIMEOUT))):
        try:
            run()
            return name
        except Exception as exc:  # noqa: BLE001 - the next model tries
            errors.append(f"{name}: {str(exc)[:100]}")
            subprocess.run(["git", "checkout", "--", "."], cwd=str(folder), capture_output=True)
            subprocess.run(["git", "clean", "-fd", "-e", "website/node_modules"], cwd=str(folder), capture_output=True)
    raise RuntimeError("; ".join(errors))


def build_one(conn, draft_id: int, title: str, body: str) -> str:
    branch = f"chart/{draft_id}"
    folder = fresh_worktree(branch)
    try:
        builder = build(TASK.format(idea=f"{title}\n\n{body}"), folder, TASK.format(idea=f"{title}\n\n{public_part(body)}"))
    except Exception as exc:  # noqa: BLE001
        record(conn, draft_id, {"status": "failed", "error": str(exc)[:200], "date": date.today().isoformat()})
        return f"{draft_id} {title}: not built ({str(exc)[:120]})"
    node_link = folder / "website/node_modules"
    changed = [l for l in git("status", "--porcelain", cwd=folder).splitlines() if not l.endswith("website/node_modules")]
    if not changed:
        record(conn, draft_id, {"status": "no change", "date": date.today().isoformat()})
        return f"{draft_id} {title}: Codex made no change"
    outcome = "needs data" if (folder / "CHART_REQUEST.md").exists() else "built"
    git("add", "-A", "--", ".", f":(exclude){node_link.relative_to(folder)}", cwd=folder)
    git("-c", "user.name=Jacob Research", "-c", "user.email=273613235+jacobresearch@users.noreply.github.com",
        "commit", "-m", f"Chart idea {draft_id}: {title} ({outcome}, built by {builder}, needs Claude's review)", cwd=folder)
    git("push", "-f", "-u", "origin", branch, cwd=folder)
    record(conn, draft_id, {"status": outcome, "branch": branch, "built_by": builder, "date": date.today().isoformat()})
    return f"{draft_id} {title}: {outcome} on {branch} (by {builder})"


def main(argv: Optional[list] = None) -> None:
    from app.ingestion.agentic import connect
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--limit", type=int, default=MAX_PER_RUN)
    p.add_argument("--status", action="store_true")
    a = p.parse_args(argv)
    conn = connect()
    try:
        if a.status:
            with conn.cursor() as cur:
                cur.execute("""SELECT COALESCE(metadata->'build'->>'status', 'queued'), count(*) FROM drafts
                               WHERE kind = 'chart_idea' AND status = 'approved' GROUP BY 1;""")
                print(", ".join(f"{s}: {n}" for s, n in cur.fetchall()) or "no approved chart ideas")
            return
        for draft_id, title, body in waiting(conn, a.limit):
            print(build_one(conn, draft_id, title, body))
    finally:
        conn.close()


if __name__ == "__main__":
    main(sys.argv[1:])
