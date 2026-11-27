import unittest
from pathlib import Path

import pandas as pd

import app as flask_app

BASE_DIR = Path(__file__).resolve().parents[1]


def build_valid_payload(**overrides):
    """Return a valid form submission dictionary for the Flask app."""
    payload = {
        "amount": "480",
        "hour_of_day": "14",
        "transaction_type": "P2P",
        "payment_app": "GPay",
        "receiver_type": "User",
        "device_type": "Android",
        "is_weekend": "0",
        "is_night_transaction": "0",
        "user_city_tier": "Tier 1",
        "user_kyc_status": "Verified",
        "user_avg_monthly_txn": "32",
        "user_avg_txn_value": "520",
        "user_loyalty_score": "0.75",
        "recurring_payment_flag": "0",
        "new_device_flag": "0",
        "ip_location_mismatch": "0",
        "failed_attempts_last_24h": "0",
        "transaction_velocity": "0",
        "amount_deviation_score": "0.35",
    }
    payload.update(overrides)
    return payload


class DatasetAndReportsTests(unittest.TestCase):
    def test_cleaned_dataset_counts_and_categories(self):
        df = pd.read_csv(BASE_DIR / "data" / "transactions_cleaned.csv")
        self.assertEqual(len(df), 20000)
        self.assertEqual(int(df["is_fraud"].sum()), 763)
        self.assertEqual(int(df["transaction_id"].duplicated().sum()), 0)

        for col, expected in flask_app.ALLOWED_CATEGORIES.items():
            actual = set(df[col].dropna().unique())
            self.assertEqual(actual, expected, f"Mismatch for category column {col}")

    def test_saved_evaluation_reports_consistency(self):
        ml_metrics = pd.read_csv(BASE_DIR / "reports" / "ml_final_test_metrics.csv")
        comparison = pd.read_csv(BASE_DIR / "reports" / "model_comparison.csv")

        self.assertEqual(len(ml_metrics), 1)
        self.assertEqual(int(ml_metrics.loc[0, "test_transactions"]), 4000)
        self.assertAlmostEqual(float(ml_metrics.loc[0, "threshold"]), 0.7)
        self.assertEqual(set(comparison["model"]), {"Rule-Based", "Logistic Regression"})


class ModelAndFlaskAppTests(unittest.TestCase):
    def setUp(self):
        flask_app.app.config["TESTING"] = True
        self.client = flask_app.app.test_client()

    def test_health_endpoint(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["model_loaded"])
        self.assertEqual(payload["threshold"], 0.7)

    def test_home_get_renders_valid_categories(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("UPI Fraud Detection System", html)
        self.assertIn('value="GPay"', html)
        self.assertNotIn("<option>Google Pay</option>", html)

    def test_low_risk_and_high_risk_predictions(self):
        low_resp = self.client.post("/", data=build_valid_payload())
        self.assertEqual(low_resp.status_code, 200)
        low_html = low_resp.get_data(as_text=True)
        self.assertIn("Prediction Result", low_html)
        self.assertIn("Likely Genuine", low_html)
        self.assertIn("Decision Threshold: 70.0%", low_html)

        high_resp = self.client.post(
            "/",
            data=build_valid_payload(
                amount="8500",
                hour_of_day="2",
                transaction_type="P2M",
                payment_app="PhonePe",
                receiver_type="Merchant",
                device_type="Web",
                is_weekend="1",
                is_night_transaction="1",
                user_city_tier="Tier 3",
                user_kyc_status="Not Verified",
                user_avg_monthly_txn="12",
                user_avg_txn_value="450",
                user_loyalty_score="0.18",
                new_device_flag="1",
                ip_location_mismatch="1",
                failed_attempts_last_24h="4",
                transaction_velocity="3",
                amount_deviation_score="4.5",
            ),
        )
        self.assertEqual(high_resp.status_code, 200)
        high_html = high_resp.get_data(as_text=True)
        self.assertIn("Prediction Result", high_html)
        self.assertIn("Potential Fraud", high_html)

    def test_validation_rejects_invalid_inputs(self):
        invalid_cases = [
            ({"amount": "-10"}, "Amount must be greater than zero."),
            ({"hour_of_day": "25"}, "Hour must be between 0 and 23."),
            ({"user_loyalty_score": "1.5"}, "User loyalty score must be between 0 and 1."),
            ({"user_avg_monthly_txn": "-1"}, "Average monthly transactions cannot be negative."),
            ({"payment_app": "UnknownApp"}, "Invalid selection for payment app."),
        ]

        for overrides, expected_msg in invalid_cases:
            with self.subTest(overrides=overrides):
                resp = self.client.post("/", data=build_valid_payload(**overrides))
                self.assertEqual(resp.status_code, 200)
                html = resp.get_data(as_text=True)
                self.assertIn(expected_msg, html)


if __name__ == "__main__":
    unittest.main()
