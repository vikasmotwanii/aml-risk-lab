"""Explainable review signals for synthetic transaction monitoring."""

from statistics import median

import pandas as pd

# These example weights are chosen for the educational exercise.
WEIGHTS = {
    "KYC needs review": 25,
    "Missing payment purpose": 25,
    "Incomplete counterparty details": 25,
    "Unusually large transaction": 40,
}


def risk_level(score):
    """Group review scores into simple priority bands."""
    if score >= 65:
        return "High"
    if score >= 40:
        return "Medium"
    if score > 0:
        return "Low"
    return "No alert"


def assess_transactions(customers, transactions):
    """Add reasons, scores and review priorities to every transaction.

    The amount rule compares a transaction to the median of earlier
    transactions from the same customer. It never uses future activity.
    """
    joined = transactions.merge(
        customers, on="customer_id", how="left", validate="many_to_one"
    )
    if joined["kyc_status"].isna().any():
        raise ValueError("Every transaction must link to a customer.")
    joined = joined.sort_values(["date", "transaction_id"]).reset_index(drop=True)

    history = {}  # One list of previous transaction amounts for each customer.
    results = []

    for row in joined.to_dict("records"):
        customer_id = row["customer_id"]
        previous_amounts = history.setdefault(customer_id, [])
        typical_amount = median(previous_amounts) if len(previous_amounts) >= 5 else None

        # Begin with no review signals, then add points for each matching rule.
        reasons = []
        if row["kyc_status"] != "Verified":
            reasons.append("KYC needs review")
        if not row["payment_purpose_complete"]:
            reasons.append("Missing payment purpose")
        if not row["counterparty_complete"]:
            reasons.append("Incomplete counterparty details")
        if typical_amount is not None and row["amount_eur"] > 4 * typical_amount:
            reasons.append("Unusually large transaction")

        score = min(100, sum(WEIGHTS[reason] for reason in reasons))
        row["risk_score"] = score
        row["risk_level"] = risk_level(score)
        row["reasons"] = "; ".join(reasons) if reasons else "None"
        row["prior_median_eur"] = typical_amount
        results.append(row)

        # Only now add the current transaction to this customer's history.
        previous_amounts.append(row["amount_eur"])

    return pd.DataFrame(results)


def customer_alert_summary(alerts):
    """Summarise active review alerts by customer, not criminal risk."""
    active = alerts.loc[alerts["status"] != "Closed"].copy()
    active["high_priority"] = active["risk_level"].eq("High").astype(int)
    summary = active.groupby(
        ["customer_id", "customer_type", "kyc_status"], as_index=False
    ).agg(
        active_alerts=("transaction_id", "size"),
        high_priority=("high_priority", "sum"),
        flagged_volume_eur=("amount_eur", "sum"),
        highest_score=("risk_score", "max"),
    )
    return summary.sort_values(
        ["high_priority", "active_alerts", "highest_score", "customer_id"],
        ascending=[False, False, False, True],
    ).reset_index(drop=True)
