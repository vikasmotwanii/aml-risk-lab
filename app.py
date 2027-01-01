"""AML Risk Lab: monitoring, alert analytics and a fictional case review workflow."""

import altair as alt
import pandas as pd
import streamlit as st

from data import DEFAULT_CUSTOMER_COUNT, DEFAULT_TRANSACTION_COUNT, generate_data
from risk_rules import WEIGHTS, assess_transactions, customer_alert_summary

st.set_page_config(page_title="AML Risk Lab", page_icon="🔎", layout="wide")

# A small amount of styling complements the native Streamlit components.
# All of the data, charts, filtering and review actions are Python.
st.markdown(
    """
    <style>
    .block-container {max-width: 1440px; padding-top: 2rem; padding-bottom: 3rem;}
    .aml-header {
        background: linear-gradient(117deg, #102D43 0%, #163E53 70%, #175653 100%);
        border-radius: 16px; padding: 27px 32px; color: #FFFFFF;
        display: flex; justify-content: space-between; align-items: center;
        flex-wrap: wrap; gap: 20px;
    }
    .aml-header h1 {font-size: 32px; line-height: 1.12; color: #FFFFFF; padding: 0; margin: 0;}
    .aml-header p {color: #C4D8E2; font-size: 14px; margin: 8px 0 0;}
    .aml-meta {text-align: right; font-size: 12px; color: #D0E6E8;}
    .aml-tag {display: inline-block; border: 1px solid #76BDB1;
        background: #255659; color: #E5F8F3; border-radius: 8px;
        padding: 6px 11px; font-size: 11px; font-weight: 700;
        letter-spacing: .07em; text-transform: uppercase; margin-bottom: 8px;}
    [data-testid="stMetric"] {
        background: white; border: 1px solid #DDE6EE; border-radius: 12px;
        padding: 17px 18px !important; min-height: 112px;
        box-shadow: 0 2px 6px #19344C08;
    }
    [data-testid="stMetricLabel"] {color: #587084; font-weight: 600;}
    [data-testid="stMetricValue"] {font-size: clamp(24px, 2.4vw, 36px); font-weight: 750;}
    [data-testid="stTabs"] button[role="tab"] {font-weight: 600; padding-left: 18px; padding-right: 18px;}
    [class*="st-key-panel_"] {background: white; border-radius: 12px;}
    [class*="st-key-panel_"] h3 {font-size: 19px; padding-top: 0; padding-bottom: 0;}
    [data-testid="stCaptionContainer"] {color: #587084;}
    .st-key-risk_high [data-testid="stMetric"] {border-left: 4px solid #C44E4E;}
    .st-key-risk_alerts [data-testid="stMetric"] {border-left: 4px solid #137E76;}
    @media (max-width: 640px) {
        .block-container {padding-top: 1rem;}
        .aml-header {padding: 20px;}
        .aml-header h1 {font-size: 27px;}
        .aml-meta {text-align: left;}
    }
    </style>
    """,
    unsafe_allow_html=True,
)

PRIORITIES = ["High", "Medium", "Low"]
PRIORITY_COLORS = ["#C44E4E", "#D99A36", "#268F87"]
STATUSES = ["Open", "In review", "Escalated", "Closed"]
STATUS_COLORS = ["#547996", "#D99A36", "#C44E4E", "#268F87"]
NAVY = "#19384D"
TEAL = "#137E76"
GRID = "#E5EBF1"
MUTED = "#63788B"


@st.cache_data
def load_data(customer_count, transaction_count):
    """Generate the same fictional dataset and apply the existing rules."""
    customers, transactions = generate_data(customer_count=customer_count, transaction_count=transaction_count)
    return customers, assess_transactions(customers, transactions)


def export_csv(table):
    """Protect spreadsheet cells against formula execution on CSV export."""
    safe = table.copy()
    for col in safe.select_dtypes(include=["object", "string"]):
        safe[col] = safe[col].map(
            lambda value: "'" + value if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")) else value
        )
    return safe.to_csv(index=False).encode("utf-8")


def prior_customer_activity(transactions, case):
    """Return only this customer's payments before the selected transaction."""
    earlier = (transactions["date"] < case["date"]) | (
        (transactions["date"] == case["date"])
        & (transactions["transaction_id"] < case["transaction_id"])
    )
    return transactions.loc[
        (transactions["customer_id"] == case["customer_id"]) & earlier
    ].sort_values(["date", "transaction_id"], ascending=False)


def chart_style(chart):
    """Shared chart formatting for clear, consistent visualisations."""
    return (
        chart.configure_view(stroke=None)
        .configure_axis(
            labelColor=MUTED, titleColor=MUTED, gridColor=GRID,
            domain=False, tickSize=0, labelFontSize=11, titleFontSize=11,
            labelPadding=7, titlePadding=10,
        )
        .configure_legend(
            labelColor=NAVY, titleColor=MUTED, labelFontSize=11,
            symbolSize=95, orient="bottom", title=None,
        )
    )


def activity_chart(transactions, alerts):
    """Plot total and flagged transactions for each day, not payment value."""
    daily = transactions.groupby("date").size().rename("All transactions").to_frame()
    daily["Review alerts"] = alerts.groupby("date").size()
    daily = daily.fillna(0).reset_index()
    daily["date"] = pd.to_datetime(daily["date"])
    long = daily.melt("date", var_name="Series", value_name="Count")
    color = alt.Color(
        "Series:N",
        scale=alt.Scale(domain=["All transactions", "Review alerts"], range=[NAVY, "#21A69A"]),
        legend=alt.Legend(orient="bottom"),
    )
    base = alt.Chart(long).encode(
        x=alt.X("date:T", title=None, axis=alt.Axis(format="%d %b", tickCount=6, grid=False)),
        y=alt.Y("Count:Q", title="Transactions", scale=alt.Scale(zero=True)),
        color=color,
        tooltip=[alt.Tooltip("date:T", title="Date", format="%d %b %Y"), "Series:N", alt.Tooltip("Count:Q", format=",.0f")],
    )
    area = base.transform_filter(alt.datum.Series == "All transactions").mark_area(opacity=0.07)
    lines = base.mark_line(strokeWidth=2.7, point=alt.OverlayMarkDef(size=26, filled=True))
    return chart_style((area + lines).properties(height=210))


def priority_chart(alerts):
    """Risk distribution across all alerts, including closed cases."""
    counts = (
        alerts["risk_level"].value_counts().reindex(PRIORITIES, fill_value=0)
        .rename_axis("Priority").reset_index(name="Alerts")
    )
    counts["Share"] = counts["Alerts"] / max(1, len(alerts))
    donut = alt.Chart(counts).mark_arc(innerRadius=62, outerRadius=100, cornerRadius=4, padAngle=0.036).encode(
        theta=alt.Theta("Alerts:Q", stack=True),
        color=alt.Color("Priority:N", scale=alt.Scale(domain=PRIORITIES, range=PRIORITY_COLORS), legend=alt.Legend(orient="bottom")),
        order=alt.Order("Priority:N", sort="ascending"),
        tooltip=["Priority:N", "Alerts:Q", alt.Tooltip("Share:Q", format=".1%")],
    )
    center = alt.Chart(pd.DataFrame({"Total": [f"{len(alerts):,}"]})).mark_text(
        fontSize=34, fontWeight="bold", color=NAVY
    ).encode(text="Total:N")
    return chart_style((donut + center).properties(height=210))


def horizontal_chart(table, label, value, order, colors):
    """A labelled bar chart with a single colour scale and readable counts."""
    base = alt.Chart(table).encode(
        y=alt.Y(f"{label}:N", title=None, sort=order, axis=alt.Axis(labelLimit=230)),
        x=alt.X(f"{value}:Q", title=None, scale=alt.Scale(zero=True, nice=True), axis=alt.Axis(tickCount=4)),
        tooltip=[f"{label}:N", f"{value}:Q"],
    )
    bars = base.mark_bar(size=19, cornerRadiusEnd=4).encode(
        color=alt.Color(f"{label}:N", scale=alt.Scale(domain=order, range=colors), legend=None)
    )
    labels = base.mark_text(align="left", dx=6, color=NAVY, fontWeight=600, fontSize=12).encode(
        text=alt.Text(f"{value}:Q", format=",.0f")
    )
    return chart_style((bars + labels).properties(height=154, padding={"right": 22, "left": 2, "top": 4, "bottom": 4}))


customers, transactions = load_data(DEFAULT_CUSTOMER_COUNT, DEFAULT_TRANSACTION_COUNT)
alerts = transactions[transactions["risk_score"] > 0].copy()

# Review status is stored only for the current browser session.
dataset_key = (DEFAULT_CUSTOMER_COUNT, DEFAULT_TRANSACTION_COUNT)
if "reviews" not in st.session_state or st.session_state.get("review_dataset") != dataset_key:
    st.session_state.reviews = {}
    st.session_state.review_dataset = dataset_key

alerts["status"] = alerts["transaction_id"].map(
    lambda tx_id: st.session_state.reviews.get(tx_id, {}).get("status", "Open")
)
alerts["notes"] = alerts["transaction_id"].map(
    lambda tx_id: st.session_state.reviews.get(tx_id, {}).get("notes", "")
)

period = f"{transactions['date'].min():%d %b} – {transactions['date'].max():%d %b %Y}"
high_priority = int(((alerts["risk_level"] == "High") & (alerts["status"] != "Closed")).sum())
open_cases = int((alerts["status"] != "Closed").sum())

st.markdown(
    f"""
    <div class="aml-header">
      <div>
        <h1>AML Risk Lab</h1>
        <p>Financial crime monitoring &amp; case investigation &nbsp;·&nbsp; Vikas Motwani</p>
      </div>
      <div class="aml-meta">
        <span class="aml-tag">Synthetic data</span><br>
        Monitoring period &nbsp;·&nbsp; {period}
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)
st.caption("Portfolio simulation using fictional records. Alerts are review prompts, not findings of financial crime.")

overview, review_queue, methodology = st.tabs(["Monitoring overview", "Review queue", "Methodology & data"])

with overview:
    st.subheader("Monitoring overview", anchor=False)
    st.caption(f"{len(customers):,} fictional customers  ·  {len(alerts) / len(transactions):.1%} review rate  ·  {open_cases:,} active cases")

    first, second, third, fourth = st.columns(4)
    first.metric("Transactions monitored", f"{len(transactions):,}", border=True)
    second.metric("Payment volume", f"€{transactions['amount_eur'].sum():,.0f}", border=True)
    with third:
        with st.container(key="risk_alerts"):
            st.metric("Review alerts", f"{len(alerts):,}", border=True)
    with fourth:
        with st.container(key="risk_high"):
            st.metric("High priority · active", high_priority, border=True)

    left, right = st.columns([1.62, 1], gap="medium")
    with left:
        with st.container(border=True, key="panel_activity"):
            st.markdown("### Daily transaction activity")
            st.caption("Monitored payments and transactions flagged for review")
            st.altair_chart(activity_chart(transactions, alerts), width="stretch", theme=None)
    with right:
        with st.container(border=True, key="panel_priority"):
            st.markdown("### Alert priority")
            st.caption("Distribution of all flagged transactions")
            st.altair_chart(priority_chart(alerts), width="stretch", theme=None)

    left, right = st.columns([1.62, 1], gap="medium")
    with left:
        with st.container(border=True, key="panel_signals"):
            st.markdown("### Review signals")
            st.caption("Rule matches • one alert can trigger multiple review signals")
            reason_counts = alerts["reasons"].str.split("; ").explode().value_counts()
            signals = reason_counts.reindex(list(WEIGHTS), fill_value=0).rename_axis("Signal").reset_index(name="Matches")
            signal_order = signals.sort_values("Matches", ascending=False)["Signal"].tolist()
            st.altair_chart(horizontal_chart(signals, "Signal", "Matches", signal_order, [TEAL] * 4), width="stretch", theme=None)
    with right:
        with st.container(border=True, key="panel_workflow"):
            st.markdown("### Case workflow")
            st.caption("Current review status in this session")
            statuses = alerts["status"].value_counts().reindex(STATUSES, fill_value=0).rename_axis("Status").reset_index(name="Cases")
            st.altair_chart(horizontal_chart(statuses, "Status", "Cases", STATUSES, STATUS_COLORS), width="stretch", theme=None)

    st.subheader("Customer alert summary", anchor=False)
    customer_summary = customer_alert_summary(alerts)
    st.caption(
        f"{len(customer_summary):,} customers have active alerts. "
        "Sorted by high-priority alerts, then total active alerts."
    )
    st.dataframe(
        customer_summary, hide_index=True, width="stretch", height=320,
        column_config={
            "customer_id": "Customer",
            "customer_type": "Customer type",
            "kyc_status": "KYC status",
            "active_alerts": "Active alerts",
            "high_priority": "High priority",
            "flagged_volume_eur": st.column_config.NumberColumn("Flagged volume (€)", format="€%.2f"),
            "highest_score": "Highest score",
        },
    )
    st.download_button("Download customer summary (CSV)", export_csv(customer_summary),
                       "aml_customer_summary.csv", "text/csv")

with review_queue:
    st.subheader("Review queue", anchor=False)
    st.caption("Filter flagged transactions, review the evidence and record an illustrative decision.")
    with st.container(border=True, key="panel_queue"):
        filter_col, status_col, search_col = st.columns([1.3, 1, 1.2])
        with filter_col:
            selected = st.multiselect("Priority", PRIORITIES, default=PRIORITIES)
        with status_col:
            status = st.selectbox("Status", ["All", *STATUSES])
        with search_col:
            search = st.text_input("Customer or transaction ID", placeholder="e.g. C001 or T00001").strip().upper()

        filtered = alerts[alerts["risk_level"].isin(selected)]
        if status != "All":
            filtered = filtered[filtered["status"] == status]
        if search:
            filtered = filtered[
                filtered["customer_id"].str.contains(search, regex=False)
                | filtered["transaction_id"].str.contains(search, regex=False)
            ]
        filtered = filtered.sort_values(["risk_score", "date"], ascending=[False, False])

        columns = ["transaction_id", "customer_id", "date", "amount_eur", "risk_level", "risk_score", "status"]
        heading, download = st.columns([2, 1])
        heading.markdown(f"**{len(filtered):,} matching cases**")
        download.download_button("Download filtered cases (CSV)", export_csv(filtered), "aml_review_queue.csv", "text/csv", width="stretch")
        st.dataframe(
            filtered[columns], hide_index=True, width="stretch", height=340,
            column_config={
                "transaction_id": "Transaction",
                "customer_id": "Customer",
                "date": st.column_config.DateColumn("Date", format="DD MMM YYYY"),
                "amount_eur": st.column_config.NumberColumn("Amount (€)", format="localized"),
                "risk_level": "Priority",
                "risk_score": st.column_config.ProgressColumn("Score / 100", min_value=0, max_value=100, format="%d"),
                "status": "Review status",
            },
        )

    if filtered.empty:
        st.info("No cases match these filters.")
    else:
        st.subheader("Investigate a case", anchor=False)
        selected_id = st.selectbox("Select a transaction to review", filtered["transaction_id"].tolist())
        case = filtered.loc[filtered["transaction_id"] == selected_id].iloc[0]

        detail, evidence = st.columns([1, 1], gap="medium")
        with detail:
            with st.container(border=True, key="panel_case"):
                st.markdown(f"### {case['transaction_id']} · {case['customer_id']}")
                st.caption(f"{case['date']:%d %b %Y} · {case['status']}")
                st.metric("Transaction amount", f"€{case['amount_eur']:,.2f}")
                context = {
                    "Customer type": case["customer_type"],
                    "KYC status": case["kyc_status"],
                    "Payment channel": case["channel"],
                    "Earlier median transaction": (
                        f"€{case['prior_median_eur']:,.2f}" if pd.notna(case["prior_median_eur"]) else "Insufficient history"
                    ),
                }
                for label, value in context.items():
                    st.write(f"**{label}:** {value}")
        with evidence:
            with st.container(border=True, key="panel_evidence"):
                st.markdown("### Explainable risk score")
                st.caption("Illustrative priority, not a probability")
                st.metric("Review score", f"{case['risk_score']}/100")
                st.progress(int(case["risk_score"]), text=f"{case['risk_level']} priority")
                st.markdown("**Why it was flagged**")
                for reason in case["reasons"].split("; "):
                    st.write(f"• {reason} (+{WEIGHTS[reason]} points)")

        with st.expander("Prior customer transaction history"):
            st.caption("Earlier fictional payments only, using the same ordering as the scoring rules.")
            history = prior_customer_activity(transactions, case)
            if history.empty:
                st.info("No earlier transactions are available for this customer.")
            else:
                history_cols = st.columns(3)
                history_cols[0].metric("Earlier payments", len(history))
                history_cols[1].metric("Earlier payment volume", f"€{history['amount_eur'].sum():,.2f}")
                history_cols[2].metric("Earlier review alerts", int((history["risk_score"] > 0).sum()))
                st.dataframe(
                    history[["transaction_id", "date", "amount_eur", "channel", "risk_level"]],
                    hide_index=True,
                    width="stretch",
                    column_config={
                        "transaction_id": "Transaction",
                        "date": st.column_config.DateColumn("Date", format="DD MMM YYYY"),
                        "amount_eur": st.column_config.NumberColumn("Amount (€)", format="localized"),
                        "channel": "Payment channel",
                        "risk_level": "Review priority",
                    },
                )

        with st.form(key=f"review_{selected_id}"):
            st.markdown("### Record review")
            new_status = st.selectbox("Review status", STATUSES, index=STATUSES.index(case["status"]))
            notes = st.text_area("Fictional investigation notes", value=case["notes"], max_chars=500, placeholder="Describe the evidence or follow-up needed.")
            if st.form_submit_button("Save review", type="primary"):
                st.session_state.reviews[selected_id] = {"status": new_status, "notes": notes}
                st.rerun()
        st.caption("Review decisions are session-only. Do not enter real customer information.")

with methodology:
    st.subheader("Methodology & data", anchor=False)
    with st.container(border=True, key="panel_methodology"):
        st.markdown("### How the risk score works")
        st.write("The monitoring rules identify illustrative signals from fictional customer and payment records. Each matching signal adds points.")
        st.table(pd.DataFrame({"Review signal": list(WEIGHTS), "Example points": list(WEIGHTS.values())}))
        st.markdown("**Priority thresholds**")
        band_cols = st.columns(3)
        band_cols[0].markdown(":green[**Low · 1–39**]")
        band_cols[1].markdown(":orange[**Medium · 40–64**]")
        band_cols[2].markdown(":red[**High · 65–100**]")
        st.write("Points are added and capped at 100. A score of zero means no example rule fired.")
        st.write("Weights are illustrative, not legal thresholds. A real monitoring system needs calibrated controls, verified data, secure records and human review.")

    with st.expander("Explore the synthetic transaction data"):
        st.dataframe(transactions, hide_index=True, width="stretch")
