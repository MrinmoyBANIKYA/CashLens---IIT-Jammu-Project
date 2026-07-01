"""
CashLens – Financial Logic
Pure-Python implementations of all financial formulas.
"""

from __future__ import annotations
from config.settings import RISK_THRESHOLDS


# ── Aging Bucket Classification ────────────────────────────────────────────────

def classify_aging_bucket(days_overdue: int) -> dict:
    """Return bucket label and colour for a given days-overdue count."""
    if days_overdue <= 0:
        return {"bucket": "Current",    "color": "#10B981"}
    elif days_overdue <= 30:
        return {"bucket": "1–30 Days",  "color": "#FBBF24"}
    elif days_overdue <= 60:
        return {"bucket": "31–60 Days", "color": "#F97316"}
    elif days_overdue <= 90:
        return {"bucket": "61–90 Days", "color": "#EF4444"}
    else:
        return {"bucket": "90+ Days",   "color": "#991B1B"}


# ── Risk Score Calculation ─────────────────────────────────────────────────────

def calculate_risk_score(
    outstanding_amount: float,
    days_overdue: int,
    credit_tier: str,
    historical_payment_score: float,
    average_invoice_amount: float,
) -> dict:
    """
    Composite 0–100 risk score.
    Weights:
      35% – days overdue  (capped at 90d)
      25% – outstanding vs avg invoice (capped at 2×)
      20% – credit tier  (A=0, B=10, C=20)
      20% – payment history (100 - history score)
    """
    if outstanding_amount <= 0:
        return {"score": 0, "level": "Low"}

    overdue_ratio  = min(days_overdue / 90, 1.0)
    overdue_pts    = overdue_ratio * 35

    avg            = average_invoice_amount or 2_000
    amount_ratio   = min(outstanding_amount / avg, 2.0)
    amount_pts     = (amount_ratio / 2) * 25

    tier_pts       = {"A": 0, "B": 10, "C": 20}.get(credit_tier, 10)

    history_pts    = (100 - historical_payment_score) * 0.20

    raw            = overdue_pts + amount_pts + tier_pts + history_pts
    score          = int(min(100, max(0, round(raw))))

    if score >= RISK_THRESHOLDS["High"]:
        level = "Critical"
    elif score >= RISK_THRESHOLDS["Medium"]:
        level = "High"
    elif score >= RISK_THRESHOLDS["Low"]:
        level = "Medium"
    else:
        level = "Low"

    return {"score": score, "level": level}


# ── Days Sales Outstanding ─────────────────────────────────────────────────────

def calculate_dso(total_ar: float, total_revenue: float, period_days: int = 30) -> float:
    """DSO = (AR / Revenue) × Period Days"""
    if total_ar <= 0:
        return 0.0
    if total_revenue <= 0:
        return round(period_days * 3.0, 1)
    return round((total_ar / total_revenue) * period_days, 1)


# ── Collection Rate ────────────────────────────────────────────────────────────

def calculate_collection_rate(collected: float, invoiced: float) -> float:
    """Collection rate as a percentage."""
    if invoiced <= 0:
        return 100.0 if collected >= 0 else 0.0
    return round((collected / invoiced) * 100, 1)


# ── Cash-Flow Projection ───────────────────────────────────────────────────────

def project_cash_flow(aging_buckets: dict) -> dict:
    """
    Project expected cash inflows over 30 / 60 / 90 days.
    Recovery probability by bucket:
      Current     → 95% / 98% / 99%
      1–30 Days   → 85% / 92% / 95%
      31–60 Days  → 45% / 65% / 75%
      61–90 Days  → 25% / 35% / 45%
      90+ Days    →  5% / 10% / 15%
    """
    cur  = aging_buckets.get("current",        0)
    d30  = aging_buckets.get("overdue_1_30",   0)
    d60  = aging_buckets.get("overdue_31_60",  0)
    d90  = aging_buckets.get("overdue_61_90",  0)
    d90p = aging_buckets.get("overdue_90_plus",0)

    return {
        "day_30": round(cur*0.95 + d30*0.85 + d60*0.45 + d90*0.25 + d90p*0.05),
        "day_60": round(cur*0.98 + d30*0.92 + d60*0.65 + d90*0.35 + d90p*0.10),
        "day_90": round(cur*0.99 + d30*0.95 + d60*0.75 + d90*0.45 + d90p*0.15),
    }
