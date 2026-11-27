# UPI Fraud Detection

## About the Project

This is a portfolio project in which I used a synthetic UPI transaction dataset to explore fraud patterns and compare two ways of flagging suspicious transactions.

I used MySQL for the SQL analysis and Python for data checks, pattern analysis, model training, evaluation, and a Flask web prototype. I first built a simple rule-based approach, then compared it with Logistic Regression. I also looked at the transactions the model classified incorrectly instead of stopping at the overall scores.

The dataset is synthetic. The results in this repository describe this dataset only; they are not actual UPI or banking fraud statistics.

## Dataset

The cleaned transaction dataset contains 20,000 records:

| Transaction label | Count |
|---|---:|
| Non-fraud | 19,237 |
| Fraud | 763 |
| Total | 20,000 |

The files include transaction, user, merchant, and fraud-label information. The transaction data contains fields such as amount, transaction type, payment app, device type, KYC status, transaction timing, and risk-related indicators.

## What I Did

### 1. Checked the data

I reviewed the available CSV files, checked row counts, missing values, duplicate transaction IDs, and fraud labels. I also compared the original transaction file with the cleaned file.

One issue I found was that `time_since_last_txn_min` contained negative values in the original data. Those values are missing in the cleaned file. This feature is not used by the current model.

I also reviewed features that might create data leakage. The model does not use transaction IDs or fields such as `status`, `balance_after_transaction`, and `transaction_frequency_score`.

There is one limitation I could not fully resolve: the original code that generated the synthetic data and fraud labels was not available. Because of that, I could not independently confirm when every feature was created in relation to the fraud label. In particular, the provenance of `transaction_velocity` and `amount_deviation_score` remains unverified. The model results should be read with this limitation in mind.

### 2. Analysed fraud patterns with SQL and Python

I used MySQL queries and Python analysis to compare fraud-labelled and non-fraud transactions across different groups.

Some of the patterns in this dataset were:

| Analysis | Result in this dataset |
|---|---:|
| P2M transaction fraud rate | 3.99% |
| Not Verified KYC fraud rate | 5.69% |
| New device and IP mismatch fraud rate | 16.67% |
| Fraud rate with four failed attempts | 8.42% |
| Night transaction fraud rate | 5.27% |
| Day transaction fraud rate | 3.12% |
| Fraud rate for amounts from ₹5,000 to ₹9,999 | 6.44% |

These are group-level rates from the synthetic dataset. They do not show that any one feature causes fraud. Some groups are also small; for example, the new-device-and-IP-mismatch group contains 42 transactions.

I compared the main SQL results with the Python analysis. The checks for transaction type, KYC status, night versus day, new device and IP mismatch, failed attempts, and amount ranges matched.

### 3. Built a rule-based baseline

For the baseline, I flagged a transaction if at least one of these conditions was true:

- The transaction used a new device.
- The IP location was mismatched.
- There were at least three failed attempts in the previous 24 hours.

I evaluated this approach on the same 4,000 test transactions used for the machine learning model.

### 4. Trained and evaluated the model

I compared Logistic Regression and Random Forest during validation. Logistic Regression was selected based on validation PR-AUC. I tested several classification thresholds and selected `0.7` because it gave the highest F1-score on the validation set.

The validation F1-score at `0.7` was 18.04%. The final test results below are from a separate set of 4,000 transactions.

| Metric | Rule-based | Logistic Regression |
|---|---:|---:|
| True positives | 56 | 48 |
| False positives | 545 | 381 |
| False negatives | 97 | 105 |
| True negatives | 3,302 | 3,466 |
| Precision | 9.32% | 11.19% |
| Recall | 36.60% | 31.37% |
| F1-score | 14.85% | 16.49% |
| Accuracy | 83.95% | 87.85% |

The rule-based approach identified eight more fraud-labelled transactions, but it also produced 164 more false positives. Logistic Regression had higher precision and F1-score, while the rule-based approach had higher recall.

Neither approach detected every fraud-labelled transaction. The results show the trade-off between finding more fraud cases and generating fewer false alerts on this dataset.

### 5. Looked at model errors

I also reviewed false positives and false negatives from the Logistic Regression test results.

For example, 33.86% of false positives involved a new device, compared with 5.92% of the full test set. Night transactions made up 58.01% of false positives, compared with 32.28% of the full test set.

These comparisons helped me see where the model was flagging non-fraud transactions and where it was missing fraud-labelled ones. They are descriptive patterns, not explanations of individual model decisions.

### 6. Built a Flask web prototype and Power BI dashboard

- `app.py` and `app/templates/index.html` provide a local Flask web interface for scoring sample transactions with the saved Logistic Regression pipeline (`threshold = 0.7`).
- `UPI_Fraud_Detection_Dashboard.pbix` provides a Power BI dashboard summarizing the analysis and model results.

## Tools Used

- Python
- Pandas and NumPy
- Scikit-learn
- Joblib
- Flask
- MySQL and SQL
- Matplotlib
- Power BI

## Project Structure

```text
UPI Fraud Detection/
├── app/
│   └── templates/
│       └── index.html
├── data/
│   ├── data_dictionary.csv
│   ├── fraud_labels.csv
│   ├── merchants.csv
│   ├── transactions.csv
│   ├── transactions_cleaned.csv
│   └── users.csv
├── src/
│   ├── analyze_error_patterns.py
│   ├── analyze_model_errors.py
│   ├── audit_data.py
│   ├── audit_data_leakage.py
│   ├── audit_fraud_labels.py
│   ├── audit_fraud_signals.py
│   ├── compare_errors_with_test_set.py
│   ├── compare_models.py
│   ├── evaluate_rules.py
│   ├── fraud_pattern_analysis.py
│   └── train_model.py
├── sql/
│   └── fraud_analysis.sql
├── reports/
│   ├── model_evaluation_report.md
│   ├── sql_analysis_report.md
│   ├── model_comparison.csv
│   ├── ml_final_test_metrics.csv
│   ├── ml_test_error_analysis.csv
│   ├── model_error_pattern_summary.csv
│   ├── error_patterns_vs_test_set.csv
│   ├── confusion_matrix_threshold_0.5.csv
│   ├── confusion_matrix_threshold_0.7.csv
│   ├── fraud_amount_vs_user_avg.csv
│   ├── fraud_by_amount_range.csv
│   ├── fraud_by_device_ip_flags.csv
│   ├── fraud_by_device_type.csv
│   ├── fraud_by_failed_attempts.csv
│   ├── fraud_by_payment_app.csv
│   ├── fraud_by_receiver_type.csv
│   ├── fraud_by_transaction_type.csv
│   ├── fraud_by_user_city_tier.csv
│   ├── fraud_by_user_kyc_status.csv
│   ├── fraud_night_vs_day.csv
│   ├── fraud_user_behavior.csv
│   └── README.md
├── tests/
│   └── test_app_and_pipeline.py
├── .gitignore
├── app.py
├── README.md
├── requirements.txt
├── model_threshold_metrics.csv
└── UPI_Fraud_Detection_Dashboard.pbix
```

The `reports/` folder also contains CSV outputs for fraud by amount range, device/IP flags, device type, failed attempts, payment app, receiver type, transaction type, city tier, KYC status, night versus day, user behaviour, and amount compared with the user's average transaction value.

Some local evaluation files, including the saved model (`reports/fraud_detection_model.pkl`) and test transaction ID lists, are excluded from Git using `.gitignore`.

## Run the Project

1. Clone the repository:

   ```bash
   git clone https://github.com/Sheetal305patel/upi-fraud-detection.git
   cd upi-fraud-detection
   ```

2. Create and activate a virtual environment (Windows PowerShell):

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

3. Install the Python packages:

   ```powershell
   pip install -r requirements.txt
   ```

4. Set up MySQL (optional, for SQL analysis):

   Create the `upi_fraud_detection` database and load the transaction data into a table named `transactions`. Then run the queries in `sql/fraud_analysis.sql`.

5. Train the model and generate evaluation artifacts:

   ```powershell
   python src/train_model.py
   python src/evaluate_rules.py
   python src/compare_models.py
   ```

   The Python scripts read the CSV files from `data/` and save their analysis outputs in `reports/`.

6. Run the automated tests:

   ```powershell
   python -m unittest discover -s tests -v
   ```

7. Launch the Flask web prototype:

   ```powershell
   python app.py
   ```

   Then open `http://127.0.0.1:5000` in your browser.

## Limitations

- The dataset is synthetic and does not represent real UPI transactions.
- The original data-generation and fraud-label generation code was not available for review.
- The timing and source of every feature could not be independently verified, so possible feature leakage cannot be ruled out completely.
- Some groups contain relatively few transactions, so their fraud rates should be interpreted carefully.
- The model has only been evaluated on this synthetic dataset and has not been validated for use in a real payment system.

## Project Status

The data checks, SQL analysis, Python analysis, rule-based evaluation, model training, model comparison, error analysis, Flask web prototype, automated tests, and Power BI dashboard file (`UPI_Fraud_Detection_Dashboard.pbix`) are in place.

This project was built for learning and portfolio purposes using synthetic data. It is not intended for production fraud detection or real banking decisions.
