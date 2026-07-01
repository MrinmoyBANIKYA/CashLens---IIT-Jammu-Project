"""
CashLens – Shared UI Helpers
Reusable components: metric cards, risk badges, formatted tables.
"""

from __future__ import annotations
import streamlit as st
from config.settings import RISK_COLORS


# ── Formatting Helpers ─────────────────────────────────────────────────────────

def fmt_currency(val: float) -> str:
    if val >= 1_000_000:
        return f"${val/1_000_000:.1f}M"
    if val >= 1_000:
        return f"${val/1_000:.1f}K"
    return f"${val:,.0f}"


def fmt_pct(val: float) -> str:
    return f"{val:.1f}%"


# ── Risk Badge ─────────────────────────────────────────────────────────────────

def risk_badge(level: str) -> str:
    color = RISK_COLORS.get(level, "#6B7280")
    return (
        f'<span style="background:{color};color:#fff;padding:2px 8px;'
        f'border-radius:12px;font-size:11px;font-weight:600;">{level}</span>'
    )


# ── KPI Metric Card ────────────────────────────────────────────────────────────

def metric_card(title: str, value: str, subtitle: str = "", delta: str = "", delta_ok: bool = True):
    """Render a styled KPI card using st.markdown."""
    delta_html = ""
    if delta:
        col = "#10B981" if delta_ok else "#EF4444"
        arrow = "▲" if delta_ok else "▼"
        delta_html = (
            f'<div style="color:{col};font-size:12px;font-weight:600;margin-top:4px;">'
            f'{arrow} {delta}</div>'
        )
    st.markdown(
        f"""
        <div class="cl-metric-card">
            <div class="cl-metric-label">{title}</div>
            <div class="cl-metric-value">{value}</div>
            {delta_html}
            <div class="cl-metric-sub">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ── Section Header ─────────────────────────────────────────────────────────────

def section_header(title: str, subtitle: str = ""):
    sub_html = f'<p style="color:#6B7280;font-size:13px;margin:2px 0 0;">{subtitle}</p>' if subtitle else ""
    st.markdown(
        f'<h3 style="margin-bottom:4px;color:#111827;font-size:18px;">{title}</h3>{sub_html}',
        unsafe_allow_html=True,
    )


# ── Alert Card ─────────────────────────────────────────────────────────────────

def alert_card(alert: dict):
    level = alert.get("risk_level", "High")
    color = RISK_COLORS.get(level, "#F97316")
    border_color = color
    st.markdown(
        f"""
        <div style="border-left:4px solid {border_color};background:#FFFBEB;
                    padding:12px 16px;border-radius:6px;margin-bottom:10px;">
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <span style="font-weight:600;font-size:13px;color:#111827;">
                    {alert.get('invoice_id','')} · {alert.get('customer_name','')}
                </span>
                {risk_badge(level)}
            </div>
            <div style="color:#374151;font-size:12px;margin-top:6px;">
                {alert.get('message','')}
            </div>
            <div style="color:#6B7280;font-size:11px;margin-top:4px;">
                ${alert.get('amount',0):,.0f} outstanding · {alert.get('days_overdue',0)} days overdue
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ── Progress Bar ───────────────────────────────────────────────────────────────

def colored_progress(label: str, value: float, max_val: float, color: str):
    pct = min(100, (value / max_val * 100)) if max_val else 0
    st.markdown(
        f"""
        <div style="margin-bottom:10px;">
            <div style="display:flex;justify-content:space-between;font-size:12px;color:#374151;">
                <span>{label}</span><span>{fmt_currency(value)}</span>
            </div>
            <div style="background:#E5E7EB;border-radius:4px;height:8px;margin-top:4px;">
                <div style="width:{pct:.1f}%;background:{color};border-radius:4px;height:8px;"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
