"""
CashLens – Application Configuration & Constants
Reads from .env if present, otherwise uses defaults.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── App Metadata ───────────────────────────────────────────────────────────────
APP_VERSION = "1.0.0"
APP_TITLE   = "CashLens"
APP_ICON    = "💰"

# ── n8n Integration ────────────────────────────────────────────────────────────
N8N_WEBHOOK_URL: str = os.getenv("N8N_WEBHOOK_URL", "http://localhost:5678/webhook/invoice-aging")
USE_N8N: bool        = os.getenv("USE_N8N", "false").lower() == "true"
APP_DEBUG: bool      = os.getenv("APP_DEBUG", "false").lower() == "true"

# ── Industry DSO Benchmarks (days) ─────────────────────────────────────────────
DSO_BENCHMARKS: dict[str, int] = {
    "Consulting":            32,
    "Manufacturing":         45,
    "Retail":                22,
    "SaaS":                  28,
    "Construction":          55,
    "Professional Services": 38,
}
DEFAULT_DSO_BENCHMARK = 30

# ── Risk Score Thresholds ──────────────────────────────────────────────────────
RISK_THRESHOLDS: dict[str, int] = {
    "Low":      25,   # score < 25 → Low
    "Medium":   50,   # 25 ≤ score < 50 → Medium
    "High":     75,   # 50 ≤ score < 75 → High
    "Critical": 100,  # score ≥ 75 → Critical
}

RISK_COLORS: dict[str, str] = {
    "Low":      "#10B981",
    "Medium":   "#FBBF24",
    "High":     "#F97316",
    "Critical": "#EF4444",
}

# ── Aging Bucket Definitions ───────────────────────────────────────────────────
AGING_BUCKETS: list[dict] = [
    {"label": "Current",    "min_days": None, "max_days": 0,   "color": "#10B981"},
    {"label": "1–30 Days",  "min_days": 1,    "max_days": 30,  "color": "#FBBF24"},
    {"label": "31–60 Days", "min_days": 31,   "max_days": 60,  "color": "#F97316"},
    {"label": "61–90 Days", "min_days": 61,   "max_days": 90,  "color": "#EF4444"},
    {"label": "90+ Days",   "min_days": 91,   "max_days": None,"color": "#991B1B"},
]

# ── Customer Count Tier Map ────────────────────────────────────────────────────
CUSTOMER_COUNT_MAP: dict[str, int] = {
    "1–10":   8,
    "11–50":  30,
    "51–200": 120,
    "200+":   250,
}

# ── Average Invoice Value Map ──────────────────────────────────────────────────
AVG_INVOICE_MAP: dict[str, float] = {
    "Under $1k":   800.0,
    "$1k–$5k":     3_000.0,
    "$5k–$20k":    12_000.0,
    "Over $20k":   25_000.0,
}
