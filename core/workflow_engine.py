"""
CashLens – Workflow Engine
Python re-implementation of the entire n8n pipeline.
Supports two modes controlled by config.settings.USE_N8N:
  • False (default) – runs all steps locally in pure Python
  • True            – POSTs to the live n8n webhook and uses real response
"""

from __future__ import annotations
import time
import datetime
import requests
import streamlit as st

from config.settings import (
    USE_N8N, N8N_WEBHOOK_URL,
    DSO_BENCHMARKS, DEFAULT_DSO_BENCHMARK,
)
from core.data_generator  import generate_customers, generate_invoices
from core.financial_logic import (
    classify_aging_bucket,
    calculate_risk_score,
    calculate_dso,
    calculate_collection_rate,
    project_cash_flow,
)
from core.alert_engine import generate_alerts


# ── Helpers ────────────────────────────────────────────────────────────────────

def _log_step(step_name: str, records_out: int | str, elapsed_ms: float, sample: object = None):
    """Append a step result to the session-state execution log."""
    if "execution_log" not in st.session_state:
        st.session_state["execution_log"] = []
    st.session_state["execution_log"].append({
        "step":        step_name,
        "records_out": str(records_out),
        "elapsed_ms":  round(elapsed_ms, 1),
        "sample":      sample,
    })


def _timer(fn, *args, **kwargs):
    """Run fn(*args, **kwargs) and return (result, elapsed_ms)."""
    t0  = time.perf_counter()
    res = fn(*args, **kwargs)
    return res, round((time.perf_counter() - t0) * 1_000, 1)


# ── Pipeline Steps ─────────────────────────────────────────────────────────────

def step_receive_webhook(params: dict) -> dict:
    t0 = time.perf_counter()
    result = {
        "business_name":       params.get("business_name", "Your Business"),
        "industry":            params.get("industry", "SaaS"),
        "customer_count_tier": params.get("customer_count_tier", "11–50"),
        "avg_invoice_value":   params.get("avg_invoice_value", "$1k–$5k"),
        "payment_terms":       params.get("payment_terms", 30),
        "risk_threshold_days": params.get("risk_threshold_days", 30),
        "target_dso":          params.get("target_dso", 30),
        "primary_concern":     params.get("primary_concern", ""),
    }
    ms = (time.perf_counter() - t0) * 1_000
    _log_step("Receive Webhook / Intake Form", 1, ms, result)
    return result


def step_generate_customers(params: dict) -> list[dict]:
    customers, ms = _timer(generate_customers, params)
    _log_step(
        "Generate Customers", len(customers), ms,
        customers[:2] if customers else [],
    )
    return customers


def step_generate_invoices(customers: list[dict], params: dict) -> list[dict]:
    invoices, ms = _timer(generate_invoices, customers, params)
    _log_step(
        "Generate Invoices", len(invoices), ms,
        invoices[:2] if invoices else [],
    )
    return invoices


def step_merge(customers: list[dict], invoices: list[dict]) -> list[dict]:
    t0       = time.perf_counter()
    cust_map = {c["customer_id"]: c for c in customers}
    merged   = []
    for inv in invoices:
        row = {**inv, **cust_map.get(inv["customer_id"], {})}
        merged.append(row)
    ms = (time.perf_counter() - t0) * 1_000
    _log_step("Merge Customers + Invoices", len(merged), ms)
    return merged


def step_calculate_aging_buckets(merged: list[dict]) -> tuple[list[dict], dict]:
    t0     = time.perf_counter()
    totals = {
        "current":         0.0,
        "overdue_1_30":    0.0,
        "overdue_31_60":   0.0,
        "overdue_61_90":   0.0,
        "overdue_90_plus": 0.0,
    }
    enriched = []
    for row in merged:
        bucket_info = classify_aging_bucket(row.get("days_overdue", 0))
        bucket      = bucket_info["bucket"]
        amt         = row.get("outstanding_amount", 0.0)
        row         = {**row, "aging_bucket": bucket, "bucket_color": bucket_info["color"]}
        enriched.append(row)
        if bucket == "Current":
            totals["current"] += amt
        elif bucket == "1–30 Days":
            totals["overdue_1_30"] += amt
        elif bucket == "31–60 Days":
            totals["overdue_31_60"] += amt
        elif bucket == "61–90 Days":
            totals["overdue_61_90"] += amt
        elif bucket == "90+ Days":
            totals["overdue_90_plus"] += amt
    ms = (time.perf_counter() - t0) * 1_000
    _log_step("Calculate Aging Buckets", len(enriched), ms, totals)
    return enriched, totals


def step_calculate_risk_scores(enriched: list[dict]) -> list[dict]:
    t0     = time.perf_counter()
    scored = []
    for row in enriched:
        risk = calculate_risk_score(
            outstanding_amount       = row.get("outstanding_amount", 0),
            days_overdue             = row.get("days_overdue", 0),
            credit_tier              = row.get("credit_tier", "B"),
            historical_payment_score = row.get("historical_payment_score", 70),
            average_invoice_amount   = row.get("average_invoice_amount", 3_000),
        )
        scored.append({**row, "risk_score": risk["score"], "risk_level": risk["level"]})
    ms = (time.perf_counter() - t0) * 1_000
    _log_step("Calculate Risk Scores", len(scored), ms,
              [{"invoice": r["invoice_id"], "score": r["risk_score"], "level": r["risk_level"]}
               for r in scored[:3]])
    return scored


def step_aggregate_by_customer(scored: list[dict], customers: list[dict]) -> list[dict]:
    t0       = time.perf_counter()
    cust_map = {c["customer_id"]: c for c in customers}

    agg: dict[str, dict] = {}
    for row in scored:
        if row.get("status") == "paid":
            continue
        cid = row["customer_id"]
        if cid not in agg:
            cust = cust_map.get(cid, {})
            agg[cid] = {
                "customer_id":              cid,
                "customer_name":            cust.get("name", cid),
                "credit_tier":              cust.get("credit_tier", "B"),
                "historical_payment_score": cust.get("historical_payment_score", 70),
                "total_outstanding":        0.0,
                "max_days_overdue":         0,
                "highest_risk_score":       0,
            }
        agg[cid]["total_outstanding"] += row.get("outstanding_amount", 0)
        agg[cid]["max_days_overdue"]   = max(
            agg[cid]["max_days_overdue"], row.get("days_overdue", 0)
        )
        agg[cid]["highest_risk_score"] = max(
            agg[cid]["highest_risk_score"], row.get("risk_score", 0)
        )

    # Derive risk level from aggregated score
    result = []
    for entry in agg.values():
        s = entry["highest_risk_score"]
        level = "Critical" if s >= 75 else "High" if s >= 50 else "Medium" if s >= 25 else "Low"
        result.append({**entry, "risk_level": level})

    result.sort(key=lambda x: -x["total_outstanding"])
    ms = (time.perf_counter() - t0) * 1_000
    _log_step("Aggregate by Customer", len(result), ms, result[:2])
    return result


def step_calculate_dso(invoices: list[dict], params: dict) -> dict:
    t0           = time.perf_counter()
    total_ar     = sum(i["outstanding_amount"] for i in invoices if i["status"] != "paid")
    total_rev    = sum(i["amount"] for i in invoices)
    collected    = total_rev - total_ar
    dso          = calculate_dso(total_ar, total_rev)
    col_rate     = calculate_collection_rate(collected, total_rev)
    target_dso   = int(params.get("target_dso", 30))
    industry     = params.get("industry", "SaaS")
    benchmark    = DSO_BENCHMARKS.get(industry, DEFAULT_DSO_BENCHMARK)
    ms           = (time.perf_counter() - t0) * 1_000
    result = {
        "dso":           dso,
        "target_dso":    target_dso,
        "benchmark_dso": benchmark,
        "collection_rate": col_rate,
        "total_ar":      total_ar,
        "total_revenue": total_rev,
    }
    _log_step("Calculate DSO", 1, ms, result)
    return result


def step_generate_alerts(invoices: list[dict], customers: list[dict], params: dict) -> list[dict]:
    alerts, ms = _timer(
        generate_alerts,
        invoices,
        customers,
        risk_threshold_days=int(params.get("risk_threshold_days", 30)),
        primary_concern=params.get("primary_concern", ""),
    )
    _log_step("Generate Alerts", len(alerts), ms, alerts[:2])
    return alerts


def step_build_payload(
    params:         dict,
    invoices:       list[dict],
    aging_totals:   dict,
    customer_table: list[dict],
    dso_data:       dict,
    alerts:         list[dict],
) -> dict:
    t0           = time.perf_counter()
    unpaid       = [i for i in invoices if i["status"] != "paid"]
    total_ar     = dso_data["total_ar"]
    critical_amt = sum(a["amount"] for a in alerts if a["risk_level"] == "Critical")
    at_risk_cnt  = sum(1 for i in unpaid if i["days_overdue"] >= 60)
    cash_proj    = project_cash_flow(aging_totals)
    ms           = (time.perf_counter() - t0) * 1_000

    payload = {
        "business_name": params.get("business_name", "Your Business"),
        "industry":      params.get("industry", "SaaS"),
        "summary": {
            "total_receivables":     round(total_ar, 2),
            "dso":                   dso_data["dso"],
            "target_dso":            dso_data["target_dso"],
            "benchmark_dso":         dso_data["benchmark_dso"],
            "collection_rate":       dso_data["collection_rate"],
            "active_invoices_count": len(unpaid),
            "critical_risk_amount":  round(critical_amt, 2),
            "invoices_at_risk_count":at_risk_cnt,
        },
        "aging_buckets":      aging_totals,
        "cash_flow_forecast": cash_proj,
        "customer_risk_table":customer_table,
        "alerts":             alerts,
        "last_updated":       datetime.datetime.utcnow().isoformat() + "Z",
    }
    _log_step("Build Dashboard Payload", 1, ms, {"total_ar": total_ar, "dso": dso_data["dso"]})
    return payload


def step_respond(payload: dict) -> dict:
    t0 = time.perf_counter()
    ms = (time.perf_counter() - t0) * 1_000
    _log_step("Respond to Frontend", 1, ms, {"status": 200, "records": len(payload.get("customer_risk_table", []))})
    return payload


# ── Main Pipeline Entry Point ──────────────────────────────────────────────────

def run_pipeline(params: dict) -> dict:
    """
    Run the full 10-step CashLens pipeline.
    If USE_N8N=True, POSTs to n8n and falls back to local execution on error.
    Always logs every step to st.session_state['execution_log'].
    """
    # Reset execution log for fresh replay
    st.session_state["execution_log"] = []

    if USE_N8N:
        try:
            resp = requests.post(
                N8N_WEBHOOK_URL,
                json=params,
                timeout=15,
                headers={"Content-Type": "application/json"},
            )
            resp.raise_for_status()
            payload = resp.json()
            _log_step("n8n Pipeline (remote)", "all", 0, {"status": "success"})
            return payload
        except Exception as exc:
            st.warning(f"⚠️ n8n unreachable ({exc}). Falling back to local engine.")

    # ── Local execution ────────────────────────────────────────────────────────
    parsed_params   = step_receive_webhook(params)
    customers       = step_generate_customers(parsed_params)
    invoices        = step_generate_invoices(customers, parsed_params)
    merged          = step_merge(customers, invoices)
    enriched, totals= step_calculate_aging_buckets(merged)
    scored          = step_calculate_risk_scores(enriched)
    customer_table  = step_aggregate_by_customer(scored, customers)
    dso_data        = step_calculate_dso(invoices, parsed_params)
    alerts          = step_generate_alerts(invoices, customers, parsed_params)
    payload         = step_build_payload(
        parsed_params, invoices, totals, customer_table, dso_data, alerts
    )
    return step_respond(payload)
