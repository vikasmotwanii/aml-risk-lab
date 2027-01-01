"""Test the Streamlit app without manually opening a browser."""

import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest


class TestDashboard(unittest.TestCase):
    def test_dashboard_and_review_workflow(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path), default_timeout=20).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "10,000")
        self.assertEqual(app.metric[2].value, "1,871")
        self.assertEqual(app.metric[3].value, "49")
        self.assertEqual(len(app.get("vega_lite_chart")), 4)
        self.assertEqual(int(app.dataframe[0].value["active_alerts"].sum()), 1871)
        self.assertEqual([tab.label for tab in app.tabs], ["Monitoring overview", "Review queue", "Methodology & data"])

        # Select high-priority cases.
        app.multiselect[0].set_value(["High"]).run()
        self.assertEqual(len(app.dataframe[1].value), 49)

        # Change the selected case's status and verify the status filter.
        app.selectbox[2].set_value("In review")
        app.text_area[0].set_value("Fictional test: request payment evidence.")
        app.button[0].click().run()
        self.assertFalse(app.exception)
        app.selectbox[0].set_value("In review").run()
        self.assertEqual(len(app.dataframe[1].value), 1)

        # A filter with no matching cases still renders without errors.
        app.text_input[0].set_value("NOT_A_CUSTOMER").run()
        self.assertFalse(app.exception)
        self.assertTrue(app.dataframe[1].value.empty)


if __name__ == "__main__":
    unittest.main()
