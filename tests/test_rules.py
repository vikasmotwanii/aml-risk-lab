"""Unit tests for transaction monitoring rules and priority scoring."""

import unittest
from datetime import date

import pandas as pd

from data import generate_data
from risk_rules import assess_transactions, customer_alert_summary, risk_level


class TestRiskRules(unittest.TestCase):
    def setUp(self):
        self.customers = pd.DataFrame([{
            "customer_id": "C001", "customer_type": "Retail", "kyc_status": "Verified"
        }])

    def payment(self, i, amount=100, **changes):
        return {
            "transaction_id": f"T{i:03}",
            "customer_id": "C001",
            "date": date(2027, 3, i),
            "amount_eur": amount,
            "channel": "Transfer",
            "payment_purpose_complete": True,
            "counterparty_complete": True,
        } | changes

    def test_normal_transaction_has_zero_score(self):
        result = assess_transactions(self.customers, pd.DataFrame([self.payment(1)]))
        self.assertEqual(result.iloc[0]["risk_score"], 0)

    def test_score_explains_missing_fields(self):
        self.customers.loc[0, "kyc_status"] = "Pending"
        row = self.payment(1, payment_purpose_complete=False, counterparty_complete=False)
        result = assess_transactions(self.customers, pd.DataFrame([row])).iloc[0]
        self.assertEqual(result["risk_score"], 75)
        self.assertEqual(result["risk_level"], "High")
        self.assertIn("Missing payment purpose", result["reasons"])

    def test_unusual_amount_uses_earlier_history(self):
        rows = [self.payment(i) for i in range(1, 6)] + [self.payment(6, 500)]
        result = assess_transactions(self.customers, pd.DataFrame(rows))
        self.assertEqual(result.iloc[-1]["prior_median_eur"], 100)
        self.assertEqual(result.iloc[-1]["risk_score"], 40)

    def test_insufficient_history_is_not_flagged_for_amount(self):
        result = assess_transactions(self.customers, pd.DataFrame([self.payment(1, 50000)]))
        self.assertEqual(result.iloc[0]["risk_score"], 0)

    def test_priority_bands(self):
        self.assertEqual([risk_level(x) for x in [0, 25, 40, 65]], ["No alert", "Low", "Medium", "High"])

    def test_customer_summary_excludes_closed_alerts(self):
        rows = [self.payment(1, payment_purpose_complete=False),
                self.payment(2, payment_purpose_complete=False, counterparty_complete=False),
                self.payment(3, payment_purpose_complete=False)]
        alerts = assess_transactions(self.customers, pd.DataFrame(rows))
        alerts["status"] = ["Open", "In review", "Closed"]
        summary = customer_alert_summary(alerts)
        self.assertEqual(len(summary), 1)
        self.assertEqual(summary.iloc[0]["active_alerts"], 2)
        self.assertEqual(summary.iloc[0]["flagged_volume_eur"], 200)
        self.assertEqual(summary.iloc[0]["highest_score"], 50)
        self.assertTrue(customer_alert_summary(alerts.assign(status="Closed")).empty)

    def test_dataset_reproducibility(self):
        customers, transactions = generate_data()
        self.assertEqual(len(customers), 500)
        self.assertEqual(len(transactions), 10000)
        self.assertTrue(transactions.equals(generate_data()[1]))
        self.assertTrue(transactions["transaction_id"].is_unique)
        self.assertEqual(len(generate_data(transaction_count=1200)[1]), 1200)
        result = assess_transactions(customers, transactions)
        self.assertTrue(result["risk_score"].between(0, 100).all())
        self.assertEqual(len(result), len(transactions))


if __name__ == "__main__":
    unittest.main()
