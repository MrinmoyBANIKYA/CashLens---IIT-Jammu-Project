<<<<<<< HEAD
# CashLens---IIT-Jammu-Project
=======
# CashLens 💰
### Invoice Aging & Cash Flow Risk Monitor

**CashLens** is a production-ready Streamlit dashboard that gives SMEs instant visibility into their accounts receivable pipeline — surfacing overdue invoices, flagging high-risk customers, and projecting 30/60/90-day cash collections. It runs entirely locally with no external dependencies, or can be wired to a live n8n automation workflow.

---

![Dashboard Screenshot](assets/screenshot.png)

> _Replace the placeholder above with a real screenshot after first run._

---

## Problem Solved

Small and mid-sized businesses lose an average of 45 days chasing overdue invoices — cash that is already earned but sitting uncollected. Without a clear picture of their Accounts Receivable (AR) aging profile, finance teams react too late, miss collection windows, and suffer preventable cash shortfalls.

CashLens solves this by converting raw invoice data into an actionable, real-time risk dashboard. It classifies every outstanding invoice into aging buckets (Current → 90+ Days), scores each customer's payment risk using a weighted formula, and projects expected cash inflows over the next 90 days — all in a single-page interface that takes under 3 minutes to configure.

---

## Tech Stack

| Layer | Technology |
|---|---|
| UI & App Server | [Streamlit](https://streamlit.io) ≥ 1.32 |
| Charts & Visualisation | [Plotly](https://plotly.com/python/) ≥ 5.18 |
| Data Manipulation | [Pandas](https://pandas.pydata.org/) ≥ 2.0 |
| Workflow Automation (optional) | [n8n](https://n8n.io) (self-hosted) |
| Config & Secrets | [python-dotenv](https://github.com/theskumar/python-dotenv) |
| HTTP Client | [requests](https://requests.readthedocs.io) |
| Language | Python ≥ 3.10 |

---

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/cashlens
cd cashlens

# 2. Create and activate a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy and configure environment variables
cp .env.example .env
# Edit .env if needed (defaults work out of the box)

# 5. Run the app
streamlit run app.py
```

The app will open at **http://localhost:8501** in your default browser.

---

## Two-Mode Operation

CashLens operates in two modes, controlled by the `USE_N8N` environment variable:

### Mode 1 — Local Python Engine (default, `USE_N8N=false`)
The app runs the complete data pipeline entirely in Python (`core/workflow_engine.py`). No external services required. Perfect for:
- GitHub demos
- Streamlit Community Cloud deployment
- Offline/air-gapped environments

### Mode 2 — Live n8n Integration (`USE_N8N=true`)
The app POSTs the intake-form payload to your n8n webhook and uses the real response. Set this up when you have n8n running locally or on a server.

Both modes produce identical output. The dashboard and workflow visualiser behave identically either way.

---

## n8n Setup (Optional)

1. [Install n8n](https://docs.n8n.io/hosting/) locally or on a VPS
2. Import the CashLens workflow JSON (available in `/n8n/` if included)
3. Start n8n: `npx n8n`
4. In your `.env`, set:
   ```
   USE_N8N=true
   N8N_WEBHOOK_URL=http://localhost:5678/webhook/invoice-aging
   ```
5. Activate the workflow in n8n and run CashLens

If n8n is unreachable, CashLens automatically falls back to the local engine with a warning.

---

## Environment Variables

Copy `.env.example` to `.env` and adjust as needed:

| Variable | Default | Description |
|---|---|---|
| `N8N_WEBHOOK_URL` | `http://localhost:5678/webhook/invoice-aging` | URL of your n8n webhook trigger |
| `USE_N8N` | `false` | Set `true` to use live n8n instead of local engine |
| `APP_DEBUG` | `false` | Enable verbose debug output |

For **Streamlit Community Cloud**, add these as **Secrets** in the dashboard (Settings → Secrets), using TOML format:
```toml
N8N_WEBHOOK_URL = "https://your-n8n-instance.com/webhook/invoice-aging"
USE_N8N = "false"
APP_DEBUG = "false"
```

---

## Project Structure

```
cashlens/
├── app.py                        # Main Streamlit entrypoint & routing
├── requirements.txt              # Pinned Python dependencies
├── .env.example                  # Environment variable template
├── .gitignore                    # Python + Streamlit ignores
├── README.md                     # This file
│
├── config/
│   └── settings.py               # App constants, DSO benchmarks, risk thresholds
│
├── core/
│   ├── data_generator.py         # Synthetic customer + invoice data generation
│   ├── financial_logic.py        # Aging buckets, risk scores, DSO, cash flow
│   ├── workflow_engine.py        # Python re-implementation of the n8n pipeline
│   └── alert_engine.py           # Alert generation from invoice + risk data
│
├── ui/
│   ├── intake_form.py            # 3-step onboarding form
│   ├── dashboard.py              # KPI cards, Plotly charts, customer table
│   ├── workflow_visualiser.py    # Animated step-by-step pipeline replay
│   └── components.py             # Shared helpers: metric cards, badges, etc.
│
└── assets/
    └── style.css                 # Custom CSS injected into Streamlit
```

---

## How the Financial Logic Works

### Aging Buckets
- Every unpaid invoice is classified by days overdue: **Current**, **1–30**, **31–60**, **61–90**, **90+ days**
- Bucket totals feed the bar chart and cash-flow recovery model
- Recovery probabilities range from 95% (Current) to 5% (90+ days) for 30-day projections

### Risk Score (0–100)
- **35%** — Days overdue ratio (capped at 90 days)
- **25%** — Outstanding amount vs customer's average invoice (capped at 2×)
- **20%** — Credit tier (A = 0 pts, B = 10 pts, C = 20 pts)
- **20%** — Payment history inversion (100 − historical score)
- Levels: Low (<25) · Medium (25–49) · High (50–74) · Critical (75+)

### Days Sales Outstanding (DSO)
- Formula: `DSO = (Total AR / Total Revenue) × Period Days`
- Compared against a configurable **target DSO** and an **industry benchmark** (e.g. SaaS = 28d, Construction = 55d)
- The dashboard highlights DSO in green (under target) or red (over target)

---

## Streamlit Community Cloud — Deployment Checklist

- [ ] Push this repo to GitHub (public or private)
- [ ] Go to [share.streamlit.io](https://share.streamlit.io) → **New app**
- [ ] Connect your GitHub repo
- [ ] Set **Main file path** to: `cashlens/app.py`
- [ ] Click **Advanced settings** → add Secrets (mirror `.env.example`)
- [ ] Click **Deploy** — takes ~2 minutes
- [ ] Share the generated URL 🎉

---

## Local Run Reference

```bash
# Standard run
streamlit run app.py

# Custom port
streamlit run app.py --server.port 8502

# Headless (no auto browser open)
streamlit run app.py --server.headless true
```

**Default URL: http://localhost:8501**

---

## Portfolio Notes

### What This Demonstrates
- **End-to-end Python engineering**: from raw data generation through financial modelling to interactive visualisation
- **Clean architecture**: separated concerns across `config/`, `core/`, and `ui/` layers with clear interfaces
- **Dual-mode design pattern**: seamless fallback from external API (n8n) to local engine without user impact
- **Financial domain knowledge**: implemented industry-standard DSO, aging bucket, and risk-scoring formulas
- **Production readiness**: environment config, `.gitignore`, pinned deps, README, deployment checklist

### Interview Talking Points
1. **"Why Streamlit over a React frontend?"** — For rapid internal-tooling prototypes where Python is the lingua franca of the finance/data team, Streamlit reduces time-to-demo by 10×. The architecture keeps the door open to swap the UI layer later.
2. **"How would you scale this to production?"** — Replace synthetic data with a real DB query (SQLAlchemy), add auth via `st.login` or a reverse proxy, containerise with Docker, and add a Redis cache for the pipeline output.
3. **"What's the hardest part of the risk score formula?"** — Calibrating weights so that a customer with a perfect credit tier but 120 days overdue still surfaces as Critical. The overdue component's 35% weight and non-linear capping at 90 days handles this edge case.
>>>>>>> f874ee2 (initial commit)
