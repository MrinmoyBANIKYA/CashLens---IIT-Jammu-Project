"""
CashLens – Alert Engine
Evaluates invoice and customer data and generates actionable risk alerts.
"""

from __future__ import annotations
from config.settings import RISK_COLORS


def generate_alerts(
    invoices: list[dict],
    customers: list[dict],
    risk_threshold_days: int = 30,
    primary_concern: str = "Identifying high-risk customers",
) -> list[dict]:
    """
    Scan invoices and raise alerts for:
      - Critically overdue invoices (days_overdue > 90 AND outstanding ≥ $5 000)
      - High-risk invoices (days_overdue ≥ risk_threshold_days AND outstanding ≥ $1 000)
    Returns a list of alert dicts, newest first.
    """
    cust_map = {c["customer_id"]: c for c in customers}
    alerts   = []

    for inv in invoices:
        if inv["status"] == "paid":
            continue
        if inv["outstanding_amount"] <= 0:
            continue

        days  = inv["days_overdue"]
        amt   = inv["outstanding_amount"]
        cust  = cust_map.get(inv["customer_id"], {})
        cname = cust.get("name", "Unknown")

        if days >= 90 and amt >= 5_000:
            alerts.append({
                "invoice_id":   inv["invoice_id"],
                "customer_name":cname,
                "amount":       amt,
                "days_overdue": days,
                "risk_level":   "Critical",
                "color":        RISK_COLORS["Critical"],
                "message":      (
                    f"Invoice {inv['invoice_id']} is critically overdue "
                    f"({days} days). Outstanding balance of "
                    f"${amt:,.0f} requires immediate action."
                ),
            })
        elif days >= risk_threshold_days and amt >= 1_000:
            alerts.append({
                "invoice_id":   inv["invoice_id"],
                "customer_name":cname,
                "amount":       amt,
                "days_overdue": days,
                "risk_level":   "High",
                "color":        RISK_COLORS["High"],
                "message":      (
                    f"Invoice {inv['invoice_id']} for {cname} is "
                    f"{days} days overdue — ${amt:,.0f} at risk."
                ),
            })

    # Sort: critical first, then by amount desc
    alerts.sort(key=lambda a: (a["risk_level"] != "Critical", -a["amount"]))

    # Tag primary concern on the first alert
    if alerts and primary_concern:
        alerts[0]["message"] = f"[{primary_concern}] " + alerts[0]["message"]

    return alerts
