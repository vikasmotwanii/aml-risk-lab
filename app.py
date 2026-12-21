"""A student-friendly Streamlit dashboard for fictional AML investigations."""

import pandas as pd
import streamlit as st

from data import generate_data
from risk_rules import WEIGHTS, assess_transactions

st.set_page_config(page_title="AML Risk Lab", page_icon="🔎", layout="wide")

st.title("AML Risk Lab")
st.caption("Financial crime monitoring · Portfolio project by Vikas Motwani")
st.info("Educational simulation using fictional records. Alerts are review prompts, not findings of financial crime.")

# 1. Generate data and apply the Python rules.
@st.cache_data
def load_data():
    customers, transactions = generate_data()
    return customers, assess_transactions(customers, transactions)


customers, transactions = load_data()
alerts = transactions[transactions["risk_score"] > 0].copy()

# Review status is stored only for the current browser session.
if "reviews" not in st.session_state:
    st.session_state.reviews = {}

alerts["status"] = alerts["transaction_id"].map(
    lambda tx_id: st.session_state.reviews.get(tx_id, {}).get("status", "Open")
)
alerts["notes"] = alerts["transaction_id"].map(
    lambda tx_id: st.session_state.reviews.get(tx_id, {}).get("notes", "")
)

# 2. Dashboard: all metrics come from the same dataset.
st.subheader("Monitoring overview")
first, second, third, fourth = st.columns(4)
first.metric("Transactions", f"{len(transactions):,}")
second.metric("Volume", f"€{transactions['amount_eur'].sum():,.0f}")
third.metric("Review alerts", f"{len(alerts):,}")
fourth.metric(
    "High priority",
    int(((alerts["risk_level"] == "High") & (alerts["status"] != "Closed")).sum()),
)
st.caption(f"{len(customers)} fictional customers · Review rate: {len(alerts) / len(transactions):.1%}")

left, right = st.columns(2)
with left:
    st.markdown("**Alert priority**")
    by_priority = alerts["risk_level"].value_counts().reindex(["Low", "Medium", "High"], fill_value=0)
    st.bar_chart(by_priority, color="#168A83")
with right:
    st.markdown("**Daily transaction activity**")
    daily = transactions.groupby("date").size().rename("Transactions")
    st.line_chart(daily, color="#2866A5")

# 3. Filter the queue and review individual alerts.
st.subheader("Review queue")
filter_col, status_col, search_col = st.columns(3)
with filter_col:
    selected = st.multiselect("Priority", ["High", "Medium", "Low"], default=["High", "Medium", "Low"])
with status_col:
    status = st.selectbox("Status", ["All", "Open", "In review", "Escalated", "Closed"])
with search_col:
    search = st.text_input("Customer or transaction ID").strip().upper()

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
st.caption(f"{len(filtered)} matching review cases")
st.dataframe(filtered[columns], hide_index=True, width="stretch")

def export_csv(table):
    """Protect spreadsheet cells against formula execution on CSV export."""
    safe = table.copy()
    for col in safe.select_dtypes(include=["object", "string"]):
        safe[col] = safe[col].map(
            lambda value: "'" + value if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")) else value
        )
    return safe.to_csv(index=False).encode("utf-8")


st.download_button("Download filtered cases (CSV)", export_csv(filtered), "aml_review_queue.csv", "text/csv")

if filtered.empty:
    st.info("No cases match these filters.")
else:
    st.subheader("Investigate a case")
    selected_id = st.selectbox("Select a transaction to review", filtered["transaction_id"].tolist())
    case = filtered.loc[filtered["transaction_id"] == selected_id].iloc[0]

    detail, evidence = st.columns(2)
    with detail:
        st.markdown(f"**{case['transaction_id']} · {case['customer_id']}**")
        st.write(f"Amount: €{case['amount_eur']:,.2f}")
        st.write(f"Customer type: {case['customer_type']}")
        st.write(f"KYC status: {case['kyc_status']}")
        st.write(f"Payment channel: {case['channel']}")
        if pd.notna(case["prior_median_eur"]):
            st.write(f"Earlier median transaction: €{case['prior_median_eur']:,.2f}")
        else:
            st.write("Earlier median: insufficient transaction history")
    with evidence:
        st.metric("Review score", f"{case['risk_score']}/100", help="Illustrative priority, not a probability.")
        st.markdown("**Why it was flagged**")
        for reason in case["reasons"].split("; "):
            st.write(f"• {reason} (+{WEIGHTS[reason]} points)")

    with st.form(key=f"review_{selected_id}"):
        statuses = ["Open", "In review", "Escalated", "Closed"]
        new_status = st.selectbox("Review status", statuses, index=statuses.index(case["status"]))
        notes = st.text_area("Fictional investigation notes", value=case["notes"], max_chars=500)
        if st.form_submit_button("Save review"):
            st.session_state.reviews[selected_id] = {"status": new_status, "notes": notes}
            st.rerun()
    st.caption("Review decisions are session-only. Do not enter real customer information.")

# 4. Explain the business purpose and scoring logic in plain language.
with st.expander("How the risk score works"):
    for reason, points in WEIGHTS.items():
        st.write(f"• {reason}: +{points}")
    st.write("Points are added and capped at 100. Medium starts at 40 and high starts at 65.")
    st.write("Weights are illustrative, not legal thresholds. A real monitoring system needs calibrated controls, verified data, secure records and human review.")

with st.expander("Explore the synthetic transaction data"):
    st.dataframe(transactions, hide_index=True, width="stretch")
