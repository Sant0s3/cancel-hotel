# CancelScope — Hotel Booking Analysis Plan

## 1. Project Overview

### Business context

The fictional Hotel Insight Group operates two properties: a city hotel and a resort hotel. Its Revenue Manager has identified cancellations as a business problem:

> "Cancellations are hurting us. Fix it!"

The request is broad, so the analysis will identify which booking categories experience the highest cancellation rates and provide evidence that can support operational decisions.

### Objective

Determine which booking groups should receive greater attention during the next booking season, particularly when considering:

- Reconfirmation calls.
- Deposit requirements.
- More restrictive cancellation policies.

The project is descriptive and inferential. It does not aim to build a cancellation prediction model.

### Expected deliverable

A ranked comparison of booking categories, including their cancellation rates, sample sizes, confidence intervals, and relevant statistical evidence.

## 2. Metrics and Analysis Scope

### Measurement definitions

| Measure | Calculation or interpretation |
|---|---|
| Cancellation rate | Number of bookings with `is_canceled = 1` divided by all bookings in the selected group. Expressed as a percentage and reported with n. |
| Median lead time | Median number of days between booking creation and arrival, calculated separately for cancelled and non-cancelled bookings. Each median receives a 95% percentile bootstrap interval. |
| Share of cancellations | P(group \| cancelled): cancellations belonging to a group divided by all cancellations in the selected scope. This is different from the group's cancellation rate. |
| Difference in rates | Difference between two cancellation percentages, expressed in percentage points (pp), with a 95% confidence interval. |

The cancellation outcome includes both cancelled reservations and no-shows because `is_canceled = 1` represents both.

### Dataset partitions

| Partition | Arrival period | Number of bookings | Purpose |
|---|---|---:|---|
| Exploration | July 2015 – December 2016 | 78,703 | Questions Q1–Q5 |
| Holdout | January – August 2017 | 40,687 | Q6 confirmation only |
| Full dataset | July 2015 – August 2017 | 119,390 | Data-quality investigation |

The 2017 observations are kept separate from the exploratory analysis. They are used once to evaluate the hypothesis selected from the earlier period.

## 3. Research Questions and Hypotheses

All hypotheses are exploratory starting points. They are not treated as established conclusions before the relevant analysis is performed.

| Question | Main measurement | Comparison | Hypothesis |
|---|---|---|---|
| **Q1 — Hotel comparison:** What is the overall cancellation rate, and how does it differ between the two properties? | Cancellation rate, sample size, and 95% CI | City Hotel versus Resort Hotel | H1: City Hotel has a higher cancellation rate. |
| **Q2 — Booking lead time:** Does the cancellation rate change according to how early a reservation is made? | Rate and n across six lead-time categories; median lead time for cancelled and kept bookings | Across lead-time bands and within each hotel | H2: Cancellation rates increase with lead time, and cancelled bookings have a higher median lead time. |
| **Q3 — Deposit and market segment:** Which deposit and market-segment categories have the highest cancellation rates? Does the lead-time relationship remain within deposit categories? | Rates and sample sizes by deposit type and market segment | Across categories and within deposit-specific lead-time groups | H3: Bookings with deposits (Non Refund or Refundable) cancel less often than No Deposit bookings. |
| **Q4 — Distribution channel:** Are Online TA and Offline TA/TO bookings associated with different cancellation rates? | Difference in percentage points and 95% CI | Online TA versus Offline TA/TO, overall and within deposit groups | H4: Online TA bookings have a higher cancellation rate. |
| **Q5 — Seasonality and customer type:** How do cancellation rates vary across arrival months and customer categories? | Monthly and customer-type cancellation rates with n | Months for each hotel and customer types | H5: Summer arrivals have higher cancellation rates than winter arrivals. |
| **Q6 — Temporal confirmation:** Does a selected exploratory pattern appear again in later bookings? | Difference in cancellation rates, effect size, and statistical evidence | 2017 holdout versus equivalent months in 2016 | The selected hypothesis, significance level, and test direction are specified in `evidence.py` before the 2017 data is examined. |

### Lead-time categories

The booking lead-time analysis uses the following intervals, constructed with `pd.cut`:

- 0–7 days
- 8–30 days
- 31–90 days
- 91–180 days
- 181–365 days
- 366 days or more

These categories provide a consistent basis for comparing booking windows.

## 4. Statistical Testing Strategy

Only the tests specified below are part of the planned inferential analysis. The hypotheses, null hypotheses, test direction, and significance levels are documented in `evidence.py` before the tests execute.

### Test A — Online TA versus Offline TA/TO

**Research question:** Do the two travel-agent channels have different cancellation rates?

- Method: Two-proportion z-test.
- Direction: Two-sided.
- Significance level: alpha = 0.05.
- Null hypothesis: The two population cancellation rates are equal.

Additional checks:

1. Run a 2×2 chi-square test with `correction=False`.
2. Confirm that the chi-square statistic equals the squared z-statistic.
3. Run a permutation test with 5,000 shuffles and seed 42.
4. Report the difference in percentage points and its 95% confidence interval.

### Test B — Market segment and cancellation outcome

**Research question:** Is cancellation outcome associated with market segment?

- Method: Chi-square test of independence using category counts.
- Null hypothesis: Market segment and cancellation outcome are independent.
- Significance level: alpha = 0.05.

Additional checks:

- Exclude categories with fewer than 100 bookings from the interpretation and test.
- Inspect expected cell counts before interpreting the result.
- Report the chi-square statistic, degrees of freedom, p-value, and Cramer's V.

### Test C — Holdout confirmation

**Research question:** Does the selected lead-time pattern remain present in later arrivals?

- Dataset: 2017 holdout.
- Comparison: No Deposit bookings made more than 90 days ahead versus those made 0–30 days ahead.
- Method: One-sided two-proportion z-test.
- Significance level: Defined in `evidence.py` before the holdout is examined.
- Minimum practical effect: 5 percentage points.

The same calendar months are used in the 2016 comparison to reduce differences caused by seasonal coverage.

### Interpretation principles

Every test result should include:

- Test statistic.
- P-value.
- Difference in cancellation rates in percentage points.
- 95% confidence interval for the effect.
- Relevant sample sizes.

A large dataset can make small differences statistically significant. Therefore, statistical significance alone is not enough to establish practical importance. Effect sizes and percentage-point differences are central to interpretation.

## 5. Dataset Investigation

### Data source and structure

The analysis uses the Hotel Booking Demand dataset distributed through TidyTuesday on 2020-02-11. The underlying research dataset is associated with Antonio, Almeida and Nunes (2019).

The dataset contains:

- 119,390 booking records.
- 32 columns.
- Two hotels located in Portugal.
- Arrivals from July 2015 through August 2017.

### Initial data inspection

Run the following command:

```powershell
python data_audit.py
```

The audit script loads `data/hotels.csv` and checks the dataset's structure, missing values, duplicate records, arrival dates, cancellation rates, outcome-related fields, and category sizes.

### Available analytical fields

**Outcome variable:**

- `is_canceled`

**Fields used for group comparisons:**

- `hotel`
- `lead_time`
- `deposit_type`
- `market_segment`
- `customer_type`
- `arrival_date_month`

**Numeric variables inspected:**

- `adr`
- `lead_time`

### Initial dataset figures

| Item | Value |
|---|---:|
| Total records | 119,390 |
| Number of columns | 32 |
| 2015 arrivals | 21,996 |
| 2016 arrivals | 56,707 |
| 2017 arrivals | 40,687 |
| Cancelled or no-show bookings | 44,224 |
| Overall cancellation rate | 37.04% |

## 6. Missing Values and Data Treatment

The raw file contains several text placeholders that pandas interprets as missing values.

| Column | Missing representation | Count | Treatment |
|---|---|---:|---|
| `agent` | `NULL` | 16,340 | Retain. Represents the absence of a travel agent and is not used as a grouping variable. |
| `company` | `NULL` | 112,593 | Retain. Represents the absence of a company and is not used in the analysis. |
| `country` | `NULL` | 488 | Retain. The guest's country is unknown and is not used as a grouping variable. |
| `children` | `NA` | 4 | Retain the records. This field is not used in the cancellation-rate calculations. |
| `meal` | `Undefined` | 1,169 | Retain. The dataset documentation treats it as SC, meaning no meal package. |

No records are removed solely because these values are missing.

## 7. Duplicate-Record Assessment

The dataset does not provide a booking identifier. A total of 31,994 rows (26.8%) are exact copies of another row.

### Overall cancellation-rate comparison

| Dataset version | Records | Cancellation rate |
|---|---:|---:|
| Original data | 119,390 | 37.04% |
| Exact duplicates removed | 87,396 | 27.49% |

### Treatment decision

All records are retained in the primary analysis.

The reason is that 78.8% of the duplicate copies belong to Groups or Offline TA/TO bookings. Multiple rooms booked together may produce identical records without representing an accidental duplicate entry.

However, this cannot be confirmed without booking IDs. Therefore, important findings are also compared against results calculated after removing exact duplicate rows.

This approach preserves the original booking volume while making the uncertainty around duplicate records explicit.

## 8. Excluded Variables and Leakage Prevention

Six columns are excluded because they directly reveal the booking outcome or contain information recorded after the outcome.

| Field | Reason for exclusion |
|---|---|
| `reservation_status` | Directly identifies whether the booking was cancelled, a no-show, or checked out. |
| `reservation_status_date` | Records the date on which the last reservation status was set; for cancelled bookings, this is the cancellation date. |
| `assigned_room_type` | The room assignment is associated with check-in, which a cancelled booking does not reach. |
| `required_car_parking_spaces` | Completed at arrival. None of the 7,416 bookings with a parking space is cancelled. |
| `booking_changes` | Includes changes made up to check-in or cancellation, potentially after the outcome. |
| `total_of_special_requests` | Requests can accumulate until arrival, meaning early cancellations have less time to collect them. |

Additional inspection of the assigned-room field shows that 5.38% of bookings with a different assigned room are cancelled, compared with 41.56% where the assigned and reserved room types match.

These fields are not used as explanatory predictors or grouping variables in the primary findings.

## 9. Sample-Size and Coverage Considerations

- Categories with fewer than 100 bookings are flagged rather than interpreted.
- `market_segment = Undefined` contains only two records.
- The 2015 data covers July through December.
- The 2017 holdout covers January through August.
- Comparisons between years must therefore use equivalent calendar months.
- Some combinations of deposit type and lead-time band have small sample sizes.
- Refundable bookings total only 162 in the full dataset, making many of their subgroup comparisons too small for reliable interpretation.

These constraints should be considered when interpreting category-level rates and confidence intervals.

## 10. Information Missing from the Dataset

Several important business questions cannot be addressed using the available columns.

| Missing information | Why it matters |
|---|---|
| Cancellation cost or lost revenue | There is no direct financial-impact measure. `adr` represents the booked daily rate, not the actual loss. |
| Guest cancellation reason | The dataset does not record why a guest cancelled. |
| Cancellation date | The available status date is excluded because it directly reflects the outcome. |
| Reconfirmation-call history | There is no record of whether a guest received a call. |
| Deposit-request history | There is no record of interventions or deposit requests. |
| Booking identifier | There is no reliable way to distinguish repeated bookings from accidental duplicate records. |

## 11. Questions Outside the Scope of This Analysis

The available data supports identifying associations, but it cannot establish the following:

**How much revenue is lost because of cancellations?**

The dataset does not contain cancellation costs, actual lost revenue, or the financial outcome of rebooking.

**Why do guests cancel?**

No cancellation-reason field or guest communication history is available.

**Would calls, deposits, or stricter policies reduce cancellations?**

The data is observational. No randomised intervention was performed, so the analysis cannot establish the causal effect of these actions.

**Are identical rows definitely duplicate bookings?**

Without a booking ID, identical records cannot be classified with certainty as duplicate entries.

**Will these findings apply to other hotels or current booking markets?**

The dataset represents only two hotels in Portugal and arrivals between July 2015 and August 2017. Generalisation requires additional data.

## 12. Execution and Reproducibility

The project uses two main Python scripts:

1. `data_audit.py` — performs the initial dataset checks and reports data-quality information.
2. `evidence.py` — runs the exploratory analysis, statistical tests, holdout validation, and figure generation.

### Run the data audit

```powershell
python data_audit.py
```

### Run the complete analysis

```powershell
python evidence.py
```

The main analysis uses the data-audit functions from `data_audit.py`. Random procedures use predefined seeds, including seed 42 for the specified bootstrap and permutation procedures.

The 2017 holdout is reserved for the final confirmation step and must not be used to develop or revise the exploratory hypotheses.

The final outputs should be reproducible from the original dataset and the project's dependency requirements.# CancelScope — Hotel Booking Analysis Plan

## 1. Project Overview

### Business context

The fictional Hotel Insight Group operates two properties: a city hotel and a resort hotel. Its Revenue Manager has identified cancellations as a business problem:

> "Cancellations are hurting us. Fix it!"

The request is broad, so the analysis will identify which booking categories experience the highest cancellation rates and provide evidence that can support operational decisions.

### Objective

Determine which booking groups should receive greater attention during the next booking season, particularly when considering:

- Reconfirmation calls.
- Deposit requirements.
- More restrictive cancellation policies.

The project is descriptive and inferential. It does not aim to build a cancellation prediction model.

### Expected deliverable

A ranked comparison of booking categories, including their cancellation rates, sample sizes, confidence intervals, and relevant statistical evidence.

## 2. Metrics and Analysis Scope

### Measurement definitions

| Measure | Calculation or interpretation |
|---|---|
| Cancellation rate | Number of bookings with `is_canceled = 1` divided by all bookings in the selected group. Expressed as a percentage and reported with n. |
| Median lead time | Median number of days between booking creation and arrival, calculated separately for cancelled and non-cancelled bookings. Each median receives a 95% percentile bootstrap interval. |
| Share of cancellations | P(group \| cancelled): cancellations belonging to a group divided by all cancellations in the selected scope. This is different from the group's cancellation rate. |
| Difference in rates | Difference between two cancellation percentages, expressed in percentage points (pp), with a 95% confidence interval. |

The cancellation outcome includes both cancelled reservations and no-shows because `is_canceled = 1` represents both.

### Dataset partitions

| Partition | Arrival period | Number of bookings | Purpose |
|---|---|---:|---|
| Exploration | July 2015 – December 2016 | 78,703 | Questions Q1–Q5 |
| Holdout | January – August 2017 | 40,687 | Q6 confirmation only |
| Full dataset | July 2015 – August 2017 | 119,390 | Data-quality investigation |

The 2017 observations are kept separate from the exploratory analysis. They are used once to evaluate the hypothesis selected from the earlier period.

## 3. Research Questions and Hypotheses

All hypotheses are exploratory starting points. They are not treated as established conclusions before the relevant analysis is performed.

| Question | Main measurement | Comparison | Hypothesis |
|---|---|---|---|
| **Q1 — Hotel comparison:** What is the overall cancellation rate, and how does it differ between the two properties? | Cancellation rate, sample size, and 95% CI | City Hotel versus Resort Hotel | H1: City Hotel has a higher cancellation rate. |
| **Q2 — Booking lead time:** Does the cancellation rate change according to how early a reservation is made? | Rate and n across six lead-time categories; median lead time for cancelled and kept bookings | Across lead-time bands and within each hotel | H2: Cancellation rates increase with lead time, and cancelled bookings have a higher median lead time. |
| **Q3 — Deposit and market segment:** Which deposit and market-segment categories have the highest cancellation rates? Does the lead-time relationship remain within deposit categories? | Rates and sample sizes by deposit type and market segment | Across categories and within deposit-specific lead-time groups | H3: Bookings with deposits (Non Refund or Refundable) cancel less often than No Deposit bookings. |
| **Q4 — Distribution channel:** Are Online TA and Offline TA/TO bookings associated with different cancellation rates? | Difference in percentage points and 95% CI | Online TA versus Offline TA/TO, overall and within deposit groups | H4: Online TA bookings have a higher cancellation rate. |
| **Q5 — Seasonality and customer type:** How do cancellation rates vary across arrival months and customer categories? | Monthly and customer-type cancellation rates with n | Months for each hotel and customer types | H5: Summer arrivals have higher cancellation rates than winter arrivals. |
| **Q6 — Temporal confirmation:** Does a selected exploratory pattern appear again in later bookings? | Difference in cancellation rates, effect size, and statistical evidence | 2017 holdout versus equivalent months in 2016 | The selected hypothesis, significance level, and test direction are specified in `evidence.py` before the 2017 data is examined. |

### Lead-time categories

The booking lead-time analysis uses the following intervals, constructed with `pd.cut`:

- 0–7 days
- 8–30 days
- 31–90 days
- 91–180 days
- 181–365 days
- 366 days or more

These categories provide a consistent basis for comparing booking windows.

## 4. Statistical Testing Strategy

Only the tests specified below are part of the planned inferential analysis. The hypotheses, null hypotheses, test direction, and significance levels are documented in `evidence.py` before the tests execute.

### Test A — Online TA versus Offline TA/TO

**Research question:** Do the two travel-agent channels have different cancellation rates?

- Method: Two-proportion z-test.
- Direction: Two-sided.
- Significance level: alpha = 0.05.
- Null hypothesis: The two population cancellation rates are equal.

Additional checks:

1. Run a 2×2 chi-square test with `correction=False`.
2. Confirm that the chi-square statistic equals the squared z-statistic.
3. Run a permutation test with 5,000 shuffles and seed 42.
4. Report the difference in percentage points and its 95% confidence interval.

### Test B — Market segment and cancellation outcome

**Research question:** Is cancellation outcome associated with market segment?

- Method: Chi-square test of independence using category counts.
- Null hypothesis: Market segment and cancellation outcome are independent.
- Significance level: alpha = 0.05.

Additional checks:

- Exclude categories with fewer than 100 bookings from the interpretation and test.
- Inspect expected cell counts before interpreting the result.
- Report the chi-square statistic, degrees of freedom, p-value, and Cramer's V.

### Test C — Holdout confirmation

**Research question:** Does the selected lead-time pattern remain present in later arrivals?

- Dataset: 2017 holdout.
- Comparison: No Deposit bookings made more than 90 days ahead versus those made 0–30 days ahead.
- Method: One-sided two-proportion z-test.
- Significance level: Defined in `evidence.py` before the holdout is examined.
- Minimum practical effect: 5 percentage points.

The same calendar months are used in the 2016 comparison to reduce differences caused by seasonal coverage.

### Interpretation principles

Every test result should include:

- Test statistic.
- P-value.
- Difference in cancellation rates in percentage points.
- 95% confidence interval for the effect.
- Relevant sample sizes.

A large dataset can make small differences statistically significant. Therefore, statistical significance alone is not enough to establish practical importance. Effect sizes and percentage-point differences are central to interpretation.

## 5. Dataset Investigation

### Data source and structure

The analysis uses the Hotel Booking Demand dataset distributed through TidyTuesday on 2020-02-11. The underlying research dataset is associated with Antonio, Almeida and Nunes (2019).

The dataset contains:

- 119,390 booking records.
- 32 columns.
- Two hotels located in Portugal.
- Arrivals from July 2015 through August 2017.

### Initial data inspection

Run the following command:

```powershell
python data_audit.py
```

The audit script loads `data/hotels.csv` and checks the dataset's structure, missing values, duplicate records, arrival dates, cancellation rates, outcome-related fields, and category sizes.

### Available analytical fields

**Outcome variable:**

- `is_canceled`

**Fields used for group comparisons:**

- `hotel`
- `lead_time`
- `deposit_type`
- `market_segment`
- `customer_type`
- `arrival_date_month`

**Numeric variables inspected:**

- `adr`
- `lead_time`

### Initial dataset figures

| Item | Value |
|---|---:|
| Total records | 119,390 |
| Number of columns | 32 |
| 2015 arrivals | 21,996 |
| 2016 arrivals | 56,707 |
| 2017 arrivals | 40,687 |
| Cancelled or no-show bookings | 44,224 |
| Overall cancellation rate | 37.04% |

## 6. Missing Values and Data Treatment

The raw file contains several text placeholders that pandas interprets as missing values.

| Column | Missing representation | Count | Treatment |
|---|---|---:|---|
| `agent` | `NULL` | 16,340 | Retain. Represents the absence of a travel agent and is not used as a grouping variable. |
| `company` | `NULL` | 112,593 | Retain. Represents the absence of a company and is not used in the analysis. |
| `country` | `NULL` | 488 | Retain. The guest's country is unknown and is not used as a grouping variable. |
| `children` | `NA` | 4 | Retain the records. This field is not used in the cancellation-rate calculations. |
| `meal` | `Undefined` | 1,169 | Retain. The dataset documentation treats it as SC, meaning no meal package. |

No records are removed solely because these values are missing.

## 7. Duplicate-Record Assessment

The dataset does not provide a booking identifier. A total of 31,994 rows (26.8%) are exact copies of another row.

### Overall cancellation-rate comparison

| Dataset version | Records | Cancellation rate |
|---|---:|---:|
| Original data | 119,390 | 37.04% |
| Exact duplicates removed | 87,396 | 27.49% |

### Treatment decision

All records are retained in the primary analysis.

The reason is that 78.8% of the duplicate copies belong to Groups or Offline TA/TO bookings. Multiple rooms booked together may produce identical records without representing an accidental duplicate entry.

However, this cannot be confirmed without booking IDs. Therefore, important findings are also compared against results calculated after removing exact duplicate rows.

This approach preserves the original booking volume while making the uncertainty around duplicate records explicit.

## 8. Excluded Variables and Leakage Prevention

Six columns are excluded because they directly reveal the booking outcome or contain information recorded after the outcome.

| Field | Reason for exclusion |
|---|---|
| `reservation_status` | Directly identifies whether the booking was cancelled, a no-show, or checked out. |
| `reservation_status_date` | Records the date on which the last reservation status was set; for cancelled bookings, this is the cancellation date. |
| `assigned_room_type` | The room assignment is associated with check-in, which a cancelled booking does not reach. |
| `required_car_parking_spaces` | Completed at arrival. None of the 7,416 bookings with a parking space is cancelled. |
| `booking_changes` | Includes changes made up to check-in or cancellation, potentially after the outcome. |
| `total_of_special_requests` | Requests can accumulate until arrival, meaning early cancellations have less time to collect them. |

Additional inspection of the assigned-room field shows that 5.38% of bookings with a different assigned room are cancelled, compared with 41.56% where the assigned and reserved room types match.

These fields are not used as explanatory predictors or grouping variables in the primary findings.

## 9. Sample-Size and Coverage Considerations

- Categories with fewer than 100 bookings are flagged rather than interpreted.
- `market_segment = Undefined` contains only two records.
- The 2015 data covers July through December.
- The 2017 holdout covers January through August.
- Comparisons between years must therefore use equivalent calendar months.
- Some combinations of deposit type and lead-time band have small sample sizes.
- Refundable bookings total only 162 in the full dataset, making many of their subgroup comparisons too small for reliable interpretation.

These constraints should be considered when interpreting category-level rates and confidence intervals.

## 10. Information Missing from the Dataset

Several important business questions cannot be addressed using the available columns.

| Missing information | Why it matters |
|---|---|
| Cancellation cost or lost revenue | There is no direct financial-impact measure. `adr` represents the booked daily rate, not the actual loss. |
| Guest cancellation reason | The dataset does not record why a guest cancelled. |
| Cancellation date | The available status date is excluded because it directly reflects the outcome. |
| Reconfirmation-call history | There is no record of whether a guest received a call. |
| Deposit-request history | There is no record of interventions or deposit requests. |
| Booking identifier | There is no reliable way to distinguish repeated bookings from accidental duplicate records. |

## 11. Questions Outside the Scope of This Analysis

The available data supports identifying associations, but it cannot establish the following:

**How much revenue is lost because of cancellations?**

The dataset does not contain cancellation costs, actual lost revenue, or the financial outcome of rebooking.

**Why do guests cancel?**

No cancellation-reason field or guest communication history is available.

**Would calls, deposits, or stricter policies reduce cancellations?**

The data is observational. No randomised intervention was performed, so the analysis cannot establish the causal effect of these actions.

**Are identical rows definitely duplicate bookings?**

Without a booking ID, identical records cannot be classified with certainty as duplicate entries.

**Will these findings apply to other hotels or current booking markets?**

The dataset represents only two hotels in Portugal and arrivals between July 2015 and August 2017. Generalisation requires additional data.

## 12. Execution and Reproducibility

The project uses two main Python scripts:

1. `data_audit.py` — performs the initial dataset checks and reports data-quality information.
2. `evidence.py` — runs the exploratory analysis, statistical tests, holdout validation, and figure generation.

### Run the data audit

```powershell
python data_audit.py
```

### Run the complete analysis

```powershell
python evidence.py
```

The main analysis uses the data-audit functions from `data_audit.py`. Random procedures use predefined seeds, including seed 42 for the specified bootstrap and permutation procedures.

The 2017 holdout is reserved for the final confirmation step and must not be used to develop or revise the exploratory hypotheses.

The final outputs should be reproducible from the original dataset and the project's dependency requirements.