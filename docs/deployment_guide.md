# Deployment & Automation Guide

## Architecture Overview

This platform is designed for **zero-cost, zero-local-path deployment** using **Power BI + GitHub + GitHub Actions**:

1. **Historical Star Schema CSVs** live in `data/processed/powerbi/` on GitHub.
2. **GitHub Actions** (`.github/workflows/refresh_live_data.yml`) executes `python -m src.live_ingest` every **6 hours** (and on manual `workflow_dispatch`), pulling live official events from **USGS**, **NASA EONET v3**, and **GDACS RSS** and committing updated CSV/JSON snapshots to `data/live/`.
3. **Power BI Desktop / Service** reads both historical and live datasets directly via `Web.Contents()` from `raw.githubusercontent.com` — **no on-premises data gateway required**.

## Step-by-Step Deployment

### 1. Enable GitHub Actions Scheduled Refresh
1. Push this repository to GitHub (`main` branch).
2. Navigate to **Settings → Actions → General → Workflow permissions** and ensure **Read and write permissions** is enabled (required so `github-actions[bot]` can commit refreshed `data/live/` files).
3. Go to **Actions → Refresh Live Disaster Feeds → Run workflow** to verify the first manual cloud run.

### 2. Publish Power BI Report
1. Open Power BI Desktop and follow [`powerbi/POWERBI_BUILD_GUIDE.md`](../powerbi/POWERBI_BUILD_GUIDE.md) to connect `BaseDataUrl` and `LiveUrl`, load `_Measures`, and import `disaster_intel_dark.json`.
2. Click **Publish** → choose your Power BI Workspace.
3. In Power BI Service → **Dataset Settings → Scheduled Refresh**:
   - Authentication method for `raw.githubusercontent.com`: **Anonymous**.
   - Schedule refresh **after** the GitHub Actions cron (e.g., 00:30, 06:30, 12:30, 18:30 UTC).
4. Optional: Publish to Web *(only for public portfolio data — never sensitive/private data)* and paste the live embed link into `README.md`.

### 3. Secrets & Security Checklist
- No API keys are needed for USGS, NASA EONET v3, or GDACS.
- `.env` is ignored via `.gitignore`; use `.env.example` as a template if connecting PostgreSQL later.
- Never hardcode local `C:\Users\...` paths inside Power Query M or Python scripts.
