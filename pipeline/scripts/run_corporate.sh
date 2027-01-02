#!/bin/zsh
# Archives new SEC filings, extracts guidance from new earnings releases, downloads new
# investor presentations into market-terminal/data/investor_pdfs/, reads them, then
# builds standard quarters from SEC company facts and checks the deck figures against them.
# Run by launchd (net.jacobjoseph.corporate) each morning; safe to run by hand.
cd "$(dirname "$0")/../../market-terminal" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin"
export PYTHONUNBUFFERED=1
# Codex before Claude for summaries, to save the Claude weekly allowance (app/llm.py, CODEX_FIRST).
# Delete this line to go back to Claude first.
export LLM_CODEX_FIRST=1  # so the log shows progress as it happens
echo "=== $(date '+%Y-%m-%d %H:%M:%S') filings ==="
./venv/bin/python -m app.run app.filings
filed=$?
echo "=== $(date '+%Y-%m-%d %H:%M:%S') guidance ==="
./venv/bin/python -m app.run app.guidance
guided=$?
echo "=== $(date '+%Y-%m-%d %H:%M:%S') download decks ==="
./venv/bin/python -m app.run app.deck_collector
collected=$?
echo "=== $(date '+%Y-%m-%d %H:%M:%S') investor decks ==="
./venv/bin/python -m app.run app.decks
decked=$?
echo "=== $(date '+%Y-%m-%d %H:%M:%S') SEC financials and cross-check ==="
./venv/bin/python -m app.run app.sec_facts
checked=$?
echo "=== $(date '+%Y-%m-%d %H:%M:%S') DePIN disclosures ==="
./venv/bin/python -m app.run app.depin_disclosures
disclosed=$?
echo "=== $(date '+%Y-%m-%d %H:%M:%S') humanoid disclosures ==="
./venv/bin/python -m app.run app.depin_disclosures --set humanoids
humanoids=$?
echo "=== $(date '+%Y-%m-%d %H:%M:%S') FDA approvals and patent cliff ==="
# fda.gov refuses GitHub's servers, so these two run here rather than in GitHub Actions.
./venv/bin/python -m app.run app.ingestion.drug_approvals
approved=$?
./venv/bin/python -m app.run app.ingestion.patent_cliff
cliff=$?
echo "=== $(date '+%Y-%m-%d %H:%M:%S') DeSci disclosures ==="
./venv/bin/python -m app.run app.depin_disclosures --set desci
desci=$?
echo "=== $(date '+%Y-%m-%d %H:%M:%S') AWS and Google Cloud revenue ==="
# Reads the earnings releases the first step keeps on this Mac.
./venv/bin/python -m app.run app.ingestion.cloud_revenue
cloud=$?
echo "=== $(date '+%Y-%m-%d %H:%M:%S') Energy and Space Economy quarterly figures ==="
# Prepares a review only; nothing reaches the website without the user.
./venv/bin/python -m app.run app.dashboard_updates
quarterly=$?
echo "=== $(date '+%Y-%m-%d %H:%M:%S') catalyst calendar ==="
# Confirmed dates for the website's Calendar: central banks, data releases, earnings from company
# investor sites, SEC crypto ETF deadlines, FDA meetings. Recorded in agent_runs; does not fail the job.
./venv/bin/python -m app.run app.catalysts
echo "=== $(date '+%Y-%m-%d %H:%M:%S') knowledge base ==="
./venv/bin/python -m app.run app.knowledge_base
known=$?
[ $filed -eq 0 ] && [ $checked -eq 0 ] && [ $known -eq 0 ] && [ $guided -eq 0 ] && [ $decked -eq 0 ] && [ $collected -eq 0 ] && [ $disclosed -eq 0 ] && [ $humanoids -eq 0 ] && [ $desci -eq 0 ] && [ $approved -eq 0 ] && [ $cliff -eq 0 ] && [ $quarterly -eq 0 ] && [ $cloud -eq 0 ]
