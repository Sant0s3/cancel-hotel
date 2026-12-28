# CancelScope: Hotel Booking Insight Report

An analysis of approximately 119,000 hotel bookings prepared for the Revenue Manager of Hotel Insight Group, a fictional company. Her request was: "Cancellations are hurting us. Fix it!"

This is the independent project for AMIT Course 2, Topic 6 (c2-t6-ip3), using a real public dataset. **The findings are documented in [EDA_REPORT.md](EDA_REPORT.md).**

## What the project does

- Translates a broad business request into measurable cancellation-rate questions.
- Compares cancellation rates across booking characteristics while considering sample sizes.
- Investigates possible confounding factors.
- Measures uncertainty using confidence intervals, bootstrap resampling, and statistical tests.
- Tests a selected finding against a separate 2017 holdout period.
- Evaluates AI-generated hypotheses against the dataset before accepting or rejecting them.

## Quick start

Run the following commands from the project directory.

### 1. Create and activate a virtual environment

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS and Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install the required packages

```bash
pip install -r requirements.txt
```

### 3. Run the analysis

```bash
python evidence.py
```

The main analysis script uses the data-audit functions from `data_audit.py`, checks the dataset, and then performs the analysis.

| | |
|---|---|
| **Runs** | Dataset validation followed by the full analysis |
| **Writes** | Figures in `figures/` and the analysis evidence register |
| **Randomness** | Random procedures use fixed seeds: 42 for the main analysis and 7 for the seed-sensitivity check |

To run the dataset audit separately:

```bash
python data_audit.py
```

Both Python files are divided into `# %%` cells and can also be executed cell by cell in VS Code.

## Project layout

```text
hotel_cancellations/
├── README.md
├── analysis_plan.md
├── data_audit.py
├── evidence.py
├── EDA_REPORT.md
├── ai_log.md
├── analysis_evidence_register.csv
├── requirements.txt
├── .gitignore
├── data/
│   └── hotels.csv
└── figures/
    ├── agent_channel_deposit_comparison.png
    ├── booking_lead_time_distribution.png
    ├── booking_mix_category_overview.png
    ├── booking_window_cancellation_gradient.png
    ├── daily_rate_distribution_diagnostics.png
    ├── deposit_group_lead_time_effect.png
    ├── hotel_deposit_customer_rate_matrix.png
    ├── lead_time_bootstrap_comparison.png
    ├── market_channel_cancellation_profile.png
    ├── monthly_hotel_cancellation_comparison.png
    ├── temporal_holdout_validation.png
    └── interactive_booking_window_dashboard.html
```

### Main files

- `analysis_plan.md` — Defines the business problem, decision context, metrics, research questions, hypotheses, and analysis methodology.
- `data_audit.py` — Checks the dataset structure, data types, missing values, duplicates, date coverage, and cancellation patterns.
- `evidence.py` — Performs the full analysis, statistical checks, sensitivity analysis, and figure generation.
- `EDA_REPORT.md` — Presents the findings, interpretations, limitations, and business implications.
- `ai_log.md` — Records the AI-generated suggestions, responses, and evaluation process.
- `analysis_evidence_register.csv` — Records the AI suggestions, supporting checks, evidence, and final verdicts.
- `requirements.txt` — Lists the pinned Python package versions.

## Requirements

The final analysis environment used Python 3.13 with the following package versions, recorded in `requirements.txt`.

| Package | Version |
|---|---:|
| pandas | 2.2.3 |
| numpy | 2.2.6 |
| scipy | 1.18.1 |
| matplotlib | 3.11.2 |
| seaborn | 0.13.2 |
| plotly | 7.2.0 |

## Data

The dataset is included in `data/hotels.csv`. The scripts load it directly from that location.

To obtain another copy, use either:

- [TidyTuesday — 2020-02-11](https://github.com/rfordatascience/tidytuesday/tree/main/data/2020/2020-02-11)
- [Direct CSV download](https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/data/2020/2020-02-11/hotels.csv)

Save the downloaded file as `hotels.csv` inside the `data/` directory.

The TidyTuesday page identifies the source as an open hotel booking demand dataset from Antonio, Almeida, and Nunes (2019).

**Dataset citation:**

Antonio, N., de Almeida, A., & Nunes, L. (2019). Hotel booking demand datasets. *Data in Brief*, 22, 41–49. https://doi.org/10.1016/j.dib.2018.11.126

Additional data notes:

- The article is open access under the CC BY 4.0 licence.
- Hotel and customer identification information was removed by the authors. The dataset therefore does not contain booking IDs or guest IDs.
- Hotel Insight Group and its Revenue Manager are fictional. The dataset itself is real and publicly available.

## Submitted version

The submitted version is represented by the latest commit on the `main` branch.