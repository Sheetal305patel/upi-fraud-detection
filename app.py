
from pathlib import Path

import joblib
import pandas as pd
from flask import Flask, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "reports" / "fraud_detection_model.pkl"

app = Flask(__name__, template_folder="app/templates")

THRESHOLD = 0.7

ALLOWED_CATEGORIES = {
    "receiver_type": {"Merchant", "User"},
    "transaction_type": {
        "P2P", "P2M", "Recharge", "Bill Payment", "EMI", "Subscription"
    },
    "payment_app": {
        "PhonePe", "GPay", "Paytm", "BHIM", "Amazon Pay", "WhatsApp Pay"
    },
    "device_type": {"Android", "iOS", "Web"},
    "user_city_tier": {"Tier 1", "Tier 2", "Tier 3"},
    "user_kyc_status": {"Verified", "Not Verified"},
}


def load_model():
    """Load the trained fraud detection pipeline if available on disk."""
    if not MODEL_PATH.exists():
        return None
    return joblib.load(MODEL_PATH)


model = load_model()


def parse_transaction_form(form):
    """Validate form inputs and build a single-row model input DataFrame."""
    amount = float(form["amount"])
    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")

    user_avg_txn_value = float(form["user_avg_txn_value"])
    if user_avg_txn_value <= 0:
        raise ValueError("Average transaction value must be greater than zero.")

    user_avg_monthly_txn = float(form["user_avg_monthly_txn"])
    if user_avg_monthly_txn < 0:
        raise ValueError("Average monthly transactions cannot be negative.")

    user_loyalty_score = float(form["user_loyalty_score"])
    if not 0 <= user_loyalty_score <= 1:
        raise ValueError("User loyalty score must be between 0 and 1.")

    hour = int(form["hour_of_day"])
    if not 0 <= hour <= 23:
        raise ValueError("Hour must be between 0 and 23.")

    is_weekend = int(form["is_weekend"])
    is_night = int(form["is_night_transaction"])
    recurring = int(form["recurring_payment_flag"])
    new_device = int(form["new_device_flag"])
    mismatch = int(form["ip_location_mismatch"])
    failed_attempts = int(form["failed_attempts_last_24h"])
    velocity = float(form["transaction_velocity"])
    deviation = float(form["amount_deviation_score"])

    binary_values = [is_weekend, is_night, recurring, new_device, mismatch]
    if any(value not in (0, 1) for value in binary_values):
        raise ValueError("Yes/No fields must be valid selections.")

    if failed_attempts < 0 or velocity < 0 or deviation < 0:
        raise ValueError("Risk indicators cannot be negative.")

    categorical_values = {}
    for field, allowed in ALLOWED_CATEGORIES.items():
        value = form[field].strip()
        if value not in allowed:
            raise ValueError(f"Invalid selection for {field.replace('_', ' ')}.")
        categorical_values[field] = value

    amount_vs_user_avg = amount / user_avg_txn_value

    return pd.DataFrame([{
        "amount": amount,
        "hour_of_day": hour,
        "is_weekend": is_weekend,
        "is_night_transaction": is_night,
        **categorical_values,
        "user_avg_monthly_txn": user_avg_monthly_txn,
        "user_avg_txn_value": user_avg_txn_value,
        "user_loyalty_score": user_loyalty_score,
        "recurring_payment_flag": recurring,
        "amount_vs_user_avg": amount_vs_user_avg,
        "new_device_flag": new_device,
        "ip_location_mismatch": mismatch,
        "failed_attempts_last_24h": failed_attempts,
        "transaction_velocity": velocity,
        "amount_deviation_score": deviation,
    }])


@app.route("/health", methods=["GET"])
def health():
    """Return service and model readiness status."""
    return jsonify({
        "status": "ok" if model is not None else "model_missing",
        "model_loaded": model is not None,
        "threshold": THRESHOLD,
    }), 200 if model is not None else 503


@app.route("/", methods=["GET", "POST"])
def home():
    result = None
    error = None
    form_data = request.form if request.method == "POST" else {}

    if request.method == "POST":
        try:
            active_model = model or load_model()
            if active_model is None:
                raise RuntimeError(
                    "Trained model file not found. Run 'python src/train_model.py' first."
                )

            transaction = parse_transaction_form(request.form)
            probability = float(active_model.predict_proba(transaction)[0][1])
            prediction = int(probability >= THRESHOLD)

            result = {
                "prediction": "Potential Fraud" if prediction else "Likely Genuine",
                "is_fraud_flagged": bool(prediction),
                "risk_score": round(probability * 100, 2),
                "threshold": THRESHOLD * 100,
            }

        except (ValueError, KeyError, RuntimeError) as exc:
            error = str(exc)
        except Exception:
            app.logger.exception("Prediction failed")
            error = "Prediction could not be completed. Please check the inputs."

    return render_template(
        "index.html",
        result=result,
        error=error,
        form_data=form_data,
    )


if __name__ == "__main__":
    app.run(debug=True)
