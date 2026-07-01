"""
CashLens – Animated Workflow Visualiser
Reads from st.session_state['execution_log'] and replays the pipeline execution
step-by-step, showing status, timing, and sample data for each node.
"""

from __future__ import annotations
import time
import json
import streamlit as st
import plotly.graph_objects as go


# ── Node Status Emoji Map ──────────────────────────────────────────────────────
STATUS_ICON = {
    "idle":     "⚪",
    "running":  "🔵",
    "complete": "✅",
    "error":    "🔴",
}


def _node_card(node: dict, status: str, highlight: bool = False) -> str:
    icon  = STATUS_ICON.get(status, "⚪")
    bg    = "#EEF2FF" if highlight else ("#F0FDF4" if status == "complete" else "#FFFFFF")
    border= "#4F46E5" if highlight else ("#10B981" if status == "complete" else "#E5E7EB")
    ms    = f"<br><span style='color:#6B7280;font-size:10px;'>{node.get('elapsed_ms','—')} ms</span>" if status == "complete" else ""
    rec   = f"<br><span style='color:#4F46E5;font-size:10px;'>{node.get('records_out','')} records</span>" if status == "complete" else ""

    return (
        f'<div style="border:2px solid {border};background:{bg};border-radius:8px;'
        f'padding:10px 12px;margin-bottom:8px;font-size:13px;">'
        f'{icon} <b>{node["step"]}</b>{ms}{rec}</div>'
    )


def render_workflow_visualiser():
    """Full-page workflow visualiser with animated replay."""
    st.markdown(
        '<h2 style="font-size:1.5rem;font-weight:800;color:#111827;">⚙️ Workflow Execution Visualiser</h2>'
        '<p style="color:#6B7280;font-size:13px;margin-bottom:20px;">'
        'Step-by-step replay of the CashLens n8n-equivalent data pipeline.</p>',
        unsafe_allow_html=True,
    )

    log: list[dict] = st.session_state.get("execution_log", [])

    if not log:
        st.info("ℹ️ No execution log found. Go to the **Dashboard** tab and run a pipeline first.")
        return

    # ── Controls ───────────────────────────────────────────────────────────────
    col_ctrl1, col_ctrl2, col_ctrl3 = st.columns([2, 2, 4])
    with col_ctrl1:
        speed = st.selectbox("Playback Speed", ["0.5×", "1×", "2×", "4×"], index=1)
    with col_ctrl2:
        replay = st.button("▶ Replay Animation", use_container_width=True)

    speed_mult = float(speed.replace("×", ""))

    # ── Static view (before replay) ────────────────────────────────────────────
    if not replay:
        st.markdown("### Pipeline Steps")
        col_nodes, col_detail = st.columns([5, 5])
        with col_nodes:
            for node in log:
                st.markdown(_node_card(node, "complete"), unsafe_allow_html=True)
        with col_detail:
            st.markdown("**Click ▶ Replay Animation to watch the live execution.**")
            # Summary stats
            total_ms  = sum(float(n.get("elapsed_ms", 0)) for n in log)
            total_rec = log[-1].get("records_out", "—") if log else "—"
            st.markdown(
                f'<div style="background:#F9FAFB;border:1px solid #E5E7EB;border-radius:8px;padding:16px;margin-top:8px;">'
                f'<b>Summary</b><br><br>'
                f'⏱ Total time: <b>{total_ms:.1f} ms</b><br>'
                f'✅ Nodes: <b>{len(log)}/10</b><br>'
                f'📦 Final output: <b>{total_rec}</b>'
                f'</div>',
                unsafe_allow_html=True,
            )
            # Timing bar chart
            _render_timing_chart(log)
        return

    # ── Animated replay ────────────────────────────────────────────────────────
    st.markdown("### Live Execution")
    progress_bar    = st.progress(0)
    col_nodes2, col_detail2 = st.columns([5, 5])
    node_placeholder = col_nodes2.empty()
    detail_placeholder = col_detail2.empty()

    states: dict[int, str] = {i: "idle" for i in range(len(log))}

    for idx, node in enumerate(log):
        # Update progress
        progress_bar.progress(int(idx / len(log) * 100))

        # Set this node running
        states[idx] = "running"
        _redraw_nodes(node_placeholder, log, states, idx)

        # Show running detail
        with detail_placeholder.container():
            st.markdown(f"**Running:** {node['step']}")
            st.markdown(f"*Records out: {node.get('records_out', '—')}*")
            sample = node.get("sample")
            if sample:
                try:
                    st.json(sample)
                except Exception:
                    st.write(sample)

        # Simulate delay proportional to elapsed_ms
        delay_s = max(0.05, float(node.get("elapsed_ms", 100)) / 1_000 / speed_mult * 4)
        time.sleep(delay_s)

        # Mark complete
        states[idx] = "complete"
        _redraw_nodes(node_placeholder, log, states, idx)

    progress_bar.progress(100)
    with detail_placeholder.container():
        st.success("🎉 Pipeline completed successfully!")
        total_ms = sum(float(n.get("elapsed_ms", 0)) for n in log)
        st.metric("Total Execution Time", f"{total_ms:.1f} ms")
        st.metric("Nodes Completed", f"{len(log)}/10")

    _render_timing_chart(log)


def _redraw_nodes(placeholder, log: list[dict], states: dict, active_idx: int):
    html_parts = []
    for i, node in enumerate(log):
        status    = states[i]
        highlight = (i == active_idx and status == "running")
        html_parts.append(_node_card(node, status, highlight))
    placeholder.markdown("".join(html_parts), unsafe_allow_html=True)


def _render_timing_chart(log: list[dict]):
    labels = [n["step"] for n in log]
    times  = [float(n.get("elapsed_ms", 0)) for n in log]

    fig = go.Figure(go.Bar(
        x=times,
        y=labels,
        orientation="h",
        marker_color="#4F46E5",
        text=[f"{t:.1f} ms" for t in times],
        textposition="outside",
        hovertemplate="<b>%{y}</b><br>%{x:.1f} ms<extra></extra>",
    ))
    fig.update_layout(
        title="Step Execution Times",
        xaxis_title="Milliseconds",
        plot_bgcolor="#FAFAFA",
        paper_bgcolor="#FFFFFF",
        font=dict(family="Inter, sans-serif", size=11),
        margin=dict(t=40, b=20, l=10, r=60),
        height=max(200, len(log) * 36),
        yaxis=dict(autorange="reversed"),
    )
    st.plotly_chart(fig, use_container_width=True)
