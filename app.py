"""
CashLens – Main Streamlit Entrypoint
app.py

Run:  streamlit run app.py
"""

from __future__ import annotations
import sys, pathlib

# Make sure sibling packages resolve correctly regardless of CWD
ROOT = pathlib.Path(__file__).parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import datetime
import streamlit as st

from config.settings import APP_TITLE, APP_ICON, APP_VERSION, USE_N8N

# ── Page config (must be first Streamlit call) ─────────────────────────────────
st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Inject custom CSS ──────────────────────────────────────────────────────────
_css_path = ROOT / "assets" / "style.css"
if _css_path.exists():
    st.markdown(f"<style>{_css_path.read_text()}</style>", unsafe_allow_html=True)

# ── Lazy imports (after sys.path is set) ───────────────────────────────────────
from core.workflow_engine import run_pipeline
from ui.intake_form       import render_intake_form, get_form_params
from ui.dashboard         import render_dashboard
from ui.workflow_visualiser import render_workflow_visualiser


# ── Session-State Initialisation ───────────────────────────────────────────────
def _init_state():
    defaults = {
        "form_complete":  False,
        "form_step":      1,
        "dashboard_data": None,
        "execution_log":  [],
        "last_refreshed": None,
        "active_page":    "Dashboard",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init_state()


# ── Sidebar ────────────────────────────────────────────────────────────────────
def _render_sidebar():
    with st.sidebar:
        st.markdown(
            f'<h1 style="color:#FFFFFF;font-size:1.5rem;font-weight:800;margin-bottom:4px;">'
            f'{APP_ICON} {APP_TITLE}</h1>'
            f'<p style="color:#A5B4FC;font-size:11px;margin-bottom:20px;">v{APP_VERSION}</p>',
            unsafe_allow_html=True,
        )

        # Navigation (only after form is complete)
        if st.session_state["form_complete"]:
            st.markdown("### Navigation")
            pages = ["Dashboard", "Workflow Visualiser", "Configure"]
            for page in pages:
                icon = {"Dashboard": "📊", "Workflow Visualiser": "⚙️", "Configure": "🔧"}[page]
                active = st.session_state["active_page"] == page
                if st.button(
                    f"{icon}  {page}",
                    key=f"nav_{page}",
                    use_container_width=True,
                    type="primary" if active else "secondary",
                ):
                    st.session_state["active_page"] = page
                    st.rerun()

            st.markdown("---")

            # Last refreshed timestamp
            if st.session_state["last_refreshed"]:
                ts = st.session_state["last_refreshed"].strftime("%H:%M:%S")
                st.markdown(
                    f'<p style="color:#A5B4FC;font-size:11px;">🕐 Last updated: {ts}</p>',
                    unsafe_allow_html=True,
                )

            # Refresh button
            if st.button("🔄 Refresh Data", use_container_width=True):
                _run_pipeline_and_store()
                st.rerun()

            st.markdown("---")

            # Mode indicator
            mode_label = "🟢 n8n Live" if USE_N8N else "🟡 Local Engine"
            st.markdown(
                f'<p style="color:#A5B4FC;font-size:11px;">Mode: {mode_label}</p>',
                unsafe_allow_html=True,
            )

            # Reset to reconfigure
            if st.button("↩ Reconfigure", use_container_width=True):
                _reset_session()
                st.rerun()

        else:
            st.markdown(
                '<p style="color:#A5B4FC;font-size:12px;">'
                'Complete the onboarding form to unlock the dashboard.</p>',
                unsafe_allow_html=True,
            )


# ── Pipeline Runner ────────────────────────────────────────────────────────────
def _run_pipeline_and_store():
    params = get_form_params()
    with st.spinner("⚙️ Running CashLens pipeline…"):
        payload = run_pipeline(params)
    st.session_state["dashboard_data"] = payload
    st.session_state["last_refreshed"] = datetime.datetime.now()


# ── Session Reset ──────────────────────────────────────────────────────────────
def _reset_session():
    keys_to_clear = [
        "form_complete", "form_step", "dashboard_data",
        "execution_log", "last_refreshed", "active_page",
    ]
    form_keys = [k for k in st.session_state if k.startswith("f_")]
    for k in keys_to_clear + form_keys:
        if k in st.session_state:
            del st.session_state[k]
    _init_state()


# ── Main Routing ───────────────────────────────────────────────────────────────
def main():
    _render_sidebar()

    # ── Intake Form ────────────────────────────────────────────────────────────
    if not st.session_state["form_complete"]:
        render_intake_form()
        # After form submission, kick off pipeline
        if st.session_state.get("form_complete"):
            _run_pipeline_and_store()
            st.session_state["active_page"] = "Dashboard"
            st.rerun()
        return

    # ── Ensure we have data ────────────────────────────────────────────────────
    if st.session_state["dashboard_data"] is None:
        _run_pipeline_and_store()
        st.rerun()

    page = st.session_state.get("active_page", "Dashboard")

    # ── Dashboard ──────────────────────────────────────────────────────────────
    if page == "Dashboard":
        render_dashboard(st.session_state["dashboard_data"])

    # ── Workflow Visualiser ────────────────────────────────────────────────────
    elif page == "Workflow Visualiser":
        render_workflow_visualiser()

    # ── Configure ─────────────────────────────────────────────────────────────
    elif page == "Configure":
        _render_configure_page()


def _render_configure_page():
    st.markdown(
        '<h2 style="font-size:1.5rem;font-weight:800;color:#111827;">🔧 Configure</h2>',
        unsafe_allow_html=True,
    )

    params = get_form_params()

    st.markdown("### Current Configuration")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**Business:** {params['business_name']}")
        st.markdown(f"**Industry:** {params['industry']}")
        st.markdown(f"**Customers:** {params['customer_count_tier']}")
        st.markdown(f"**Avg Invoice:** {params['avg_invoice_value']}")
    with col2:
        st.markdown(f"**Payment Terms:** Net {params['payment_terms']}")
        st.markdown(f"**Risk Threshold:** {params['risk_threshold_days']} days")
        st.markdown(f"**Target DSO:** {params['target_dso']} days")
        st.markdown(f"**Primary Concern:** {params['primary_concern']}")

    st.markdown("---")
    st.markdown("### Environment")
    from config.settings import N8N_WEBHOOK_URL, USE_N8N, APP_VERSION
    st.markdown(f"**Mode:** {'n8n Live' if USE_N8N else 'Local Python Engine'}")
    if USE_N8N:
        st.markdown(f"**n8n URL:** `{N8N_WEBHOOK_URL}`")
    st.markdown(f"**App Version:** {APP_VERSION}")

    st.markdown("---")
    if st.button("↩ Reconfigure Business Profile", type="primary"):
        _reset_session()
        st.rerun()


if __name__ == "__main__":
    main()
