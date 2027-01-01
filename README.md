# AML Risk Lab

**Financial Crime & AML Transaction Monitoring · Vikas Motwani**

**Live dashboard:** [Launch AML Risk Lab](https://vikas-aml-risk-lab.streamlit.app/)

An interactive Python dashboard that monitors fictional transactions, explains anti-money-laundering (AML) review signals, and helps an analyst prioritise cases. It combines finance and compliance concepts with Python data analysis.

> Educational portfolio project. All customer records and payments are synthetic. A flagged transaction is a review prompt, not proof of money laundering.

## What the dashboard does

| Feature | What it shows |
|---|---|
| Monitoring overview | KPI cards for monitored payments, volume, alerts and active high-priority cases |
| Alert analytics | Daily activity, priority distribution, matching review signals and live session workflow status |
| Customer alert summary | Group active alerts by customer and export a prioritised list for review |
| Review queue | Filter alerts by priority, status or customer/transaction ID; inspect scores and export matching records |
| Case investigation | Inspect the transaction, KYC status, previous activity and scoring reasons |
| Case review | Add fictional notes, change the status and download a CSV |

### Demo results

The default dataset (fixed random seed) contains **500 fictional customers**, **10,000 transactions** and approximately **€32.98 million** in payment volume. Using the four example review rules, it produces **1,871 alerts**: 1,509 low, 313 medium and 49 high priority. These are simulation results, not estimates of actual crime.

## How to run it

Install Python 3.11 or newer and download/clone this repository. Open a terminal in the project folder:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local address displayed in the terminal. If your Mac uses `python3`, replace `python` with `python3`. The dashboard runs locally with Python, Pandas, Streamlit and Altair; no external database or API keys are required.

## Project structure

| File | Purpose |
|---|---|
| `data.py` | Generates fictional customer and transaction data with Python |
| `risk_rules.py` | Applies four explainable controls and calculates review scores |
| `app.py` | Displays the Streamlit dashboard, filters and review workflow |
| `.streamlit/config.toml` | Dashboard theme and visual styling |
| `requirements.txt` | Lists the Python libraries used |
| `tests/` | Checks the scoring logic and dashboard behavior |

## Understand the AML logic

KYC means **Know Your Customer**: verifying customer identity and understanding their profile. Transaction monitoring helps identify activity that may require further investigation.

This project assigns illustrative points when review signals occur:

| Signal | Example score |
|---|---:|
| KYC record needs review | +25 |
| Payment purpose is missing | +25 |
| Counterparty details are incomplete | +25 |
| Activity is unusual compared with earlier payments | +40 |

For example, a payment with missing purpose (+25) and incomplete counterparty details (+25) receives **50 points**, classified as medium review priority.

Scores are summed and capped at 100. Low: 1–39; medium: 40–64; high: 65–100. A score of zero means no example rule fired. The activity comparison uses prior customer transactions only, ordering same-day ties by synthetic transaction ID, and skips customers without sufficient history. These are educational choices, not regulatory thresholds, probabilities or validated criminal-risk estimates.

## Skills demonstrated

- **Python:** rule-based transaction assessment, reproducible data generation and automated testing.
- **Pandas:** joining tables, filtering rows, grouping records and calculating totals.
- **Streamlit and Altair:** building a professional, interactive dashboard with Python-native data visualisations.
- **Financial crime:** KYC, monitoring, review prioritisation and documenting decisions.

## Run the tests

```bash
python -m unittest discover -s tests -v
```

The tests cover individual signals, priority bands, historical data handling, reproducibility, chart rendering, empty filters and the dashboard review workflow.

## Limitations and next steps

The project uses synthetic data, period-level KYC snapshots and simple fixed scores. It does not perform sanctions screening, real identity verification or regulatory reporting. Review notes are saved only in the current Streamlit session; never enter real personal data. A real monitoring system requires verified data, governed controls, calibration, security, audit logs and human oversight.

Future improvements: better historical features, a permanent decision log and improved evaluation on labeled synthetic scenarios.
