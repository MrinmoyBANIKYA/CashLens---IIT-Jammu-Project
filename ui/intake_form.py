"""
CashLens – 3-Step Intake Form
Collects business profile, payment terms, and goals.
Stores results in st.session_state and triggers the pipeline.
"""

from __future__ import annotations
import streamlit as st
from config.settings import DSO_BENCHMARKS


def _step_indicator(current: int):
    steps = ["Business Profile", "Payment & Risk", "Goals & Benchmarks"]
    cols  = st.columns(len(steps))
    for i, (col, label) in enumerate(zip(cols, steps), start=1):
        with col:
            active  = i == current
            done    = i < current
            bg      = "#4F46E5" if active else ("#10B981" if done else "#E5E7EB")
            fg      = "#fff"    if (active or done) else "#6B7280"
            prefix  = "✓ " if done else ""
            st.markdown(
                f'<div style="text-align:center;padding:8px;background:{bg};'
                f'color:{fg};border-radius:8px;font-size:12px;font-weight:600;">'
                f'{prefix}Step {i} · {label}</div>',
                unsafe_allow_html=True,
            )
    st.markdown("<br>", unsafe_allow_html=True)


def render_intake_form():
    """
    Renders the active form step.
    Returns True when the form has been fully submitted and pipeline should run.
    """
    step = st.session_state.get("form_step", 1)

    st.markdown(
        '<h1 style="font-size:2rem;font-weight:800;color:#111827;">💰 Welcome to CashLens</h1>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p style="color:#6B7280;font-size:15px;margin-bottom:24px;">'
        "Answer a few quick questions and we'll build your personalised "
        "Invoice Aging & Cash Flow Risk dashboard.</p>",
        unsafe_allow_html=True,
    )

    _step_indicator(step)

    # ── Step 1: Business Profile ───────────────────────────────────────────────
    if step == 1:
        with st.form("step1"):
            st.subheader("Business Profile")
            name = st.text_input(
                "Business Name",
                value=st.session_state.get("f_business_name", ""),
                placeholder="e.g. Acme Corp",
            )
            industry = st.selectbox(
                "Industry",
                list(DSO_BENCHMARKS.keys()),
                index=list(DSO_BENCHMARKS.keys()).index(
                    st.session_state.get("f_industry", "SaaS")
                ),
            )
            customer_count = st.selectbox(
                "Number of active customers",
                ["1–10", "11–50", "51–200", "200+"],
                index=["1–10","11–50","51–200","200+"].index(
                    st.session_state.get("f_customer_count_tier", "11–50")
                ),
            )
            avg_invoice = st.selectbox(
                "Average invoice value",
                ["Under $1k", "$1k–$5k", "$5k–$20k", "Over $20k"],
                index=["Under $1k","$1k–$5k","$5k–$20k","Over $20k"].index(
                    st.session_state.get("f_avg_invoice_value", "$1k–$5k")
                ),
            )
            submitted = st.form_submit_button("Next Step →", use_container_width=True)
            if submitted:
                if not name.strip():
                    st.error("Please enter your business name.")
                else:
                    st.session_state["f_business_name"]       = name.strip()
                    st.session_state["f_industry"]            = industry
                    st.session_state["f_customer_count_tier"] = customer_count
                    st.session_state["f_avg_invoice_value"]   = avg_invoice
                    st.session_state["form_step"]             = 2
                    st.rerun()

    # ── Step 2: Payment Terms & Risk Tolerance ─────────────────────────────────
    elif step == 2:
        with st.form("step2"):
            st.subheader("Payment Terms & Risk Tolerance")
            payment_terms = st.selectbox(
                "Standard payment terms",
                [15, 30, 45, 60],
                index=[15,30,45,60].index(
                    st.session_state.get("f_payment_terms", 30)
                ),
                format_func=lambda x: f"Net {x}",
            )
            risk_days = st.slider(
                "Days overdue before flagging as high-risk",
                min_value=15, max_value=90,
                value=st.session_state.get("f_risk_threshold_days", 30),
                step=5,
                help="Invoices overdue by more than this many days will trigger risk alerts.",
            )
            col1, col2 = st.columns(2)
            with col1:
                back = st.form_submit_button("← Back", use_container_width=True)
            with col2:
                nxt  = st.form_submit_button("Next Step →", use_container_width=True)
            if back:
                st.session_state["form_step"] = 1
                st.rerun()
            if nxt:
                st.session_state["f_payment_terms"]       = payment_terms
                st.session_state["f_risk_threshold_days"] = risk_days
                st.session_state["form_step"]             = 3
                st.rerun()

    # ── Step 3: Goals & Benchmarks ─────────────────────────────────────────────
    elif step == 3:
        industry_benchmark = DSO_BENCHMARKS.get(
            st.session_state.get("f_industry", "SaaS"), 30
        )
        with st.form("step3"):
            st.subheader("Goals & Benchmarks")
            st.info(
                f"💡 Industry benchmark for **{st.session_state.get('f_industry','SaaS')}** "
                f"is **{industry_benchmark} days** DSO."
            )
            target_dso = st.number_input(
                "Your target Days Sales Outstanding (DSO)",
                min_value=10, max_value=120,
                value=st.session_state.get("f_target_dso", industry_benchmark),
                step=1,
            )
            concern = st.selectbox(
                "Primary cash-flow concern",
                [
                    "Identifying high-risk customers",
                    "Reducing overall DSO",
                    "Automating collection reminders",
                    "Predicting cash shortfalls",
                ],
                index=[
                    "Identifying high-risk customers",
                    "Reducing overall DSO",
                    "Automating collection reminders",
                    "Predicting cash shortfalls",
                ].index(st.session_state.get("f_primary_concern", "Identifying high-risk customers")),
            )
            col1, col2 = st.columns(2)
            with col1:
                back = st.form_submit_button("← Back", use_container_width=True)
            with col2:
                gen  = st.form_submit_button("🚀 Generate My Dashboard", use_container_width=True)
            if back:
                st.session_state["form_step"] = 2
                st.rerun()
            if gen:
                st.session_state["f_target_dso"]      = int(target_dso)
                st.session_state["f_primary_concern"]  = concern
                # Mark form as complete
                st.session_state["form_complete"] = True
                st.rerun()

    return st.session_state.get("form_complete", False)


def get_form_params() -> dict:
    """Extract collected form values from session_state into a params dict."""
    return {
        "business_name":       st.session_state.get("f_business_name", "Your Business"),
        "industry":            st.session_state.get("f_industry", "SaaS"),
        "customer_count_tier": st.session_state.get("f_customer_count_tier", "11–50"),
        "avg_invoice_value":   st.session_state.get("f_avg_invoice_value", "$1k–$5k"),
        "payment_terms":       st.session_state.get("f_payment_terms", 30),
        "risk_threshold_days": st.session_state.get("f_risk_threshold_days", 30),
        "target_dso":          st.session_state.get("f_target_dso", 30),
        "primary_concern":     st.session_state.get("f_primary_concern", ""),
    }
