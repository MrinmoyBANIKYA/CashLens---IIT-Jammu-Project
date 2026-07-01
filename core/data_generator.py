"""
CashLens – Synthetic Data Generator
Generates realistic customer and invoice datasets based on intake-form parameters.
"""

from __future__ import annotations
import random
from datetime import date, timedelta
from config.settings import CUSTOMER_COUNT_MAP, AVG_INVOICE_MAP

# Deterministic seed so results are reproducible within a session
_RNG = random.Random(42)

COMPANY_NAMES = [
    "Apex Solutions", "Beacon Enterprises", "Vertex Ventures", "Delta Dynamics",
    "Nova Industries", "Summit Holdings", "Quantum Quest", "Starlight Systems",
    "Nexus Networks", "Echo Solutions", "Alpha Corp", "Omega LLC", "Zeta Tech",
    "Pinnacle Group", "Horizon Co", "Meridian Labs", "Vanguard Partners",
    "Synergy Global", "Pulse Media", "Crestview Holdings", "Infinity Group",
    "Atlas Logistics", "Elysian Designs", "Genesis Tech", "Oracle Retail",
    "Cobalt Systems", "Ironclad Ventures", "Luminary Group", "Paragon Tech",
    "Radiant Corp",
]


def generate_customers(params: dict) -> list[dict]:
    """
    Generate synthetic customer records scaled to the intake-form inputs.

    params keys used:
      customer_count_tier  – e.g. "11–50"
      industry             – e.g. "SaaS"
      avg_invoice_value    – e.g. "$1k–$5k"
      payment_terms        – int, e.g. 30
    """
    num        = CUSTOMER_COUNT_MAP.get(params.get("customer_count_tier", "11–50"), 30)
    industry   = params.get("industry", "SaaS")
    avg_inv    = AVG_INVOICE_MAP.get(params.get("avg_invoice_value", "$1k–$5k"), 3_000.0)
    base_terms = int(params.get("payment_terms", 30))

    credit_tiers = ["A", "B", "C"]
    customers    = []

    for i in range(num):
        name        = COMPANY_NAMES[i % len(COMPANY_NAMES)]
        # Make name unique when num > len(COMPANY_NAMES)
        suffix      = f" {i // len(COMPANY_NAMES) + 1}" if i >= len(COMPANY_NAMES) else ""
        credit_tier = credit_tiers[(i * 3) % len(credit_tiers)]

        # Adjust payment terms by credit tier
        if credit_tier == "A":
            pt = max(15, base_terms - 15)
        elif credit_tier == "C":
            pt = min(90, base_terms + 15)
        else:
            pt = base_terms

        customers.append({
            "customer_id":              f"cust_{1000 + i}",
            "name":                     name + suffix,
            "industry":                 industry,
            "credit_tier":              credit_tier,
            "payment_terms_days":       pt,
            "historical_payment_score": 40 + ((i * 13) % 61),
            "average_invoice_amount":   avg_inv * (0.7 + (i % 7) * 0.1),
        })

    return customers


def generate_invoices(customers: list[dict], params: dict, today: date | None = None) -> list[dict]:
    """
    Generate synthetic invoice records for the given customer list.

    Produces ~4 invoices per customer with realistic due-date distributions:
      40% current / future
      25% 1–30 days overdue
      20% 31–60 days overdue
      10% 61–90 days overdue
       5% 90+ days overdue
    """
    if today is None:
        today = date.today()

    avg_inv   = AVG_INVOICE_MAP.get(params.get("avg_invoice_value", "$1k–$5k"), 3_000.0)
    invoices  = []
    inv_idx   = 0

    for cust in customers:
        num_invoices = 4
        for j in range(num_invoices):
            inv_idx += 1
            roll = (inv_idx * 7) % 100  # deterministic "random" 0–99

            # Determine overdue offset (positive = due in future, negative = overdue)
            if roll < 40:
                offset = 5 + (inv_idx % 20)          # current
            elif roll < 65:
                offset = -(1 + (inv_idx % 29))        # 1–30 days overdue
            elif roll < 85:
                offset = -(31 + (inv_idx % 29))       # 31–60
            elif roll < 95:
                offset = -(61 + (inv_idx % 29))       # 61–90
            else:
                offset = -(91 + (inv_idx % 60))       # 90+

            pt        = cust["payment_terms_days"]
            due_date  = today + timedelta(days=offset)
            issue_date= due_date - timedelta(days=pt)

            # Invoice amount: mix of small/large
            amount = avg_inv * (0.5 + (inv_idx % 10) * 0.15)
            amount = round(amount, 2)

            # Status
            if offset >= 0:
                status = "paid" if (inv_idx % 4 == 0) else "unpaid"
            else:
                status = "partial" if (inv_idx % 8 == 0) else "unpaid"

            days_overdue = 0
            if status != "paid" and today > due_date:
                days_overdue = (today - due_date).days

            outstanding = (
                0.0            if status == "paid"
                else amount * 0.4 if status == "partial"
                else amount
            )

            invoices.append({
                "invoice_id":        f"INV-{5000 + inv_idx}",
                "customer_id":       cust["customer_id"],
                "issue_date":        issue_date.isoformat(),
                "due_date":          due_date.isoformat(),
                "amount":            amount,
                "outstanding_amount":round(outstanding, 2),
                "status":            status,
                "days_overdue":      days_overdue,
            })

    return invoices
