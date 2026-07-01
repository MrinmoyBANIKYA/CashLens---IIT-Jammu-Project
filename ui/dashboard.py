"""
CashLens – Main KPI Dashboard
Renders all charts, metrics, tables, and alerts using Plotly.
"""

from __future__ import annotations
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

from config.settings import RISK_COLORS, AGING_BUCKETS
from ui.components import (
    metric_card, section_header, alert_card, colored_progress,
    fmt_currency, fmt_pct, risk_badge,
)


# ── KPI Row ────────────────────────────────────────────────────────────────────

def _render_kpi_row(payload: dict):
    summary = payload.get("summary", {})
    params  = {"target_dso": payload.get("summary", {}).get("target_dso", 30)}

    total_ar  = summary.get("total_receivables", 0)
    dso       = summary.get("dso", 0)
    target    = summary.get("target_dso", 30)
    bench     = summary.get("benchmark_dso", 30)
    col_rate  = summary.get("collection_rate", 0)
    at_risk   = summary.get("invoices_at_risk_count", 0)
    crit_amt  = summary.get("critical_risk_amount", 0)
    active_inv= summary.get("active_invoices_count", 0)

    dso_ok    = dso <= target
    dso_delta = f"{abs(dso - target):.0f}d vs target"

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card(
            "Total AR Outstanding",
            fmt_currency(total_ar),
            f"{active_inv} unpaid invoices",
        )
    with c2:
        metric_card(
            "Days Sales Outstanding",
            f"{dso}d",
            f"Target {target}d · Benchmark {bench}d",
            delta=dso_delta,
            delta_ok=dso_ok,
        )
    with c3:
        metric_card(
            "Invoices at Risk",
            str(at_risk),
            f"{fmt_currency(crit_amt)} critical exposure",
            delta=f"{at_risk} > 60d overdue",
            delta_ok=(at_risk == 0),
        )
    with c4:
        metric_card(
            "Collection Rate",
            fmt_pct(col_rate),
            "Target: 88%",
            delta=f"{abs(col_rate - 88):.1f}pp vs 88%",
            delta_ok=(col_rate >= 88),
        )
    st.markdown("<br>", unsafe_allow_html=True)


# ── Aging Chart ────────────────────────────────────────────────────────────────

def _render_aging_chart(payload: dict):
    buckets = payload.get("aging_buckets", {})
    labels  = ["Current", "1–30 Days", "31–60 Days", "61–90 Days", "90+ Days"]
    keys    = ["current", "overdue_1_30", "overdue_31_60", "overdue_61_90", "overdue_90_plus"]
    colors  = [b["color"] for b in AGING_BUCKETS]
    values  = [buckets.get(k, 0) for k in keys]

    fig = go.Figure(go.Bar(
        x=labels,
        y=values,
        marker_color=colors,
        text=[fmt_currency(v) for v in values],
        textposition="outside",
        hovertemplate="<b>%{x}</b><br>$%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        title="Accounts Receivable Aging Breakdown",
        yaxis_title="Outstanding Amount (USD)",
        plot_bgcolor="#FAFAFA",
        paper_bgcolor="#FFFFFF",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(t=50, b=20, l=10, r=10),
        height=380,
        showlegend=False,
    )
    fig.update_yaxes(tickprefix="$", gridcolor="#F3F4F6")
    st.plotly_chart(fig, use_container_width=True)


# ── Risk Donut ─────────────────────────────────────────────────────────────────

def _render_risk_donut(payload: dict):
    table  = payload.get("customer_risk_table", [])
    counts = {"Low": 0, "Medium": 0, "High": 0, "Critical": 0}
    for row in table:
        lv = row.get("risk_level", "Low")
        counts[lv] = counts.get(lv, 0) + 1

    labels = list(counts.keys())
    values = list(counts.values())
    colors = [RISK_COLORS[l] for l in labels]

    fig = go.Figure(go.Pie(
        labels=labels,
        values=values,
        hole=0.62,
        marker_colors=colors,
        textinfo="label+percent",
        hovertemplate="<b>%{label}</b><br>%{value} customers<extra></extra>",
    ))
    fig.update_layout(
        title="Customer Risk Distribution",
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(t=50, b=20, l=10, r=10),
        height=380,
        showlegend=True,
        legend=dict(orientation="v", x=1.02, y=0.5),
    )
    st.plotly_chart(fig, use_container_width=True)


# ── Cash Flow Forecast ─────────────────────────────────────────────────────────

def _render_cash_flow_forecast(payload: dict):
    cf = payload.get("cash_flow_forecast", {})
    d30, d60, d90 = cf.get("day_30", 0), cf.get("day_60", 0), cf.get("day_90", 0)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=["30 Days", "60 Days", "90 Days"],
        y=[d30, d60, d90],
        mode="lines+markers+text",
        text=[fmt_currency(v) for v in [d30, d60, d90]],
        textposition="top center",
        line=dict(color="#4F46E5", width=3),
        marker=dict(size=10, color="#4F46E5"),
        fill="tozeroy",
        fillcolor="rgba(79,70,229,0.08)",
        hovertemplate="<b>%{x}</b><br>Expected: $%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        title="Cash Collection Forecast",
        yaxis_title="Expected Collections (USD)",
        plot_bgcolor="#FAFAFA",
        paper_bgcolor="#FFFFFF",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(t=50, b=20, l=10, r=10),
        height=300,
    )
    fig.update_yaxes(tickprefix="$", gridcolor="#F3F4F6")
    st.plotly_chart(fig, use_container_width=True)


# ── Customer Risk Table ────────────────────────────────────────────────────────

def _render_customer_table(payload: dict):
    table = payload.get("customer_risk_table", [])
    if not table:
        st.info("No overdue customer data found.")
        return

    rows = []
    for r in table[:25]:
        rows.append({
            "Customer":      r.get("customer_name", ""),
            "Credit Tier":   r.get("credit_tier", ""),
            "Outstanding":   fmt_currency(r.get("total_outstanding", 0)),
            "Max Overdue":   f"{r.get('max_days_overdue', 0)}d",
            "Risk Level":    r.get("risk_level", ""),
            "History Score": f"{r.get('historical_payment_score', 0):.0f}/100",
        })

    df = pd.DataFrame(rows)

    # Style risk level column
    def style_risk(val):
        color = RISK_COLORS.get(val, "#6B7280")
        return f"color: {color}; font-weight: 600;"

    styled = df.style.applymap(style_risk, subset=["Risk Level"])
    st.dataframe(styled, use_container_width=True, hide_index=True)


# ── Aging Progress Bars ────────────────────────────────────────────────────────

def _render_aging_breakdown(payload: dict):
    buckets = payload.get("aging_buckets", {})
    total   = sum(buckets.values()) or 1
    items   = [
        ("Current",    buckets.get("current",         0), "#10B981"),
        ("1–30 Days",  buckets.get("overdue_1_30",    0), "#FBBF24"),
        ("31–60 Days", buckets.get("overdue_31_60",   0), "#F97316"),
        ("61–90 Days", buckets.get("overdue_61_90",   0), "#EF4444"),
        ("90+ Days",   buckets.get("overdue_90_plus", 0), "#991B1B"),
    ]
    for label, value, color in items:
        colored_progress(label, value, total, color)


# ── Main Dashboard Renderer ────────────────────────────────────────────────────

def render_dashboard(payload: dict):
    biz  = payload.get("business_name", "Your Business")
    ind  = payload.get("industry", "")
    updated = payload.get("last_updated", "")[:19].replace("T", " ") + " UTC"

    st.markdown(
        f'<h2 style="font-size:1.6rem;font-weight:800;color:#111827;margin-bottom:2px;">'
        f'💰 {biz} — Invoice Aging Dashboard</h2>'
        f'<p style="color:#6B7280;font-size:13px;margin-bottom:20px;">'
        f'{ind} · Last updated: {updated}</p>',
        unsafe_allow_html=True,
    )

    # KPI Cards
    _render_kpi_row(payload)

    # Charts row
    col_left, col_right = st.columns([6, 4])
    with col_left:
        _render_aging_chart(payload)
    with col_right:
        _render_risk_donut(payload)

    # Cash flow + Aging breakdown
    col_cf, col_ab = st.columns([6, 4])
    with col_cf:
        _render_cash_flow_forecast(payload)
    with col_ab:
        section_header("Aging Breakdown", "Amount by bucket")
        st.markdown("<br>", unsafe_allow_html=True)
        _render_aging_breakdown(payload)

    # Customer risk ledger
    st.markdown("---")
    section_header("Customer Risk Ledger", "Top 25 customers by outstanding balance")
    _render_customer_table(payload)

    # Alerts
    alerts = payload.get("alerts", [])
    if alerts:
        st.markdown("---")
        section_header("Risk Alerts", f"{len(alerts)} active alerts")
        for alert in alerts[:10]:
            alert_card(alert)
    else:
        st.success("✅ No critical risk alerts — all invoices within threshold.")
