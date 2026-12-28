# CancelScope: Hotel Booking Analysis and Business Insights

**Abdelrahman Mohamed · Senior Instructor · AMIT Course 2 Independent Project (c2-t6-ip3)**

All statistics and reported results in this document are reproduced by executing `python evidence.py`.

## Executive Summary

During 2015–2016, 78,703 hotel bookings were recorded, and 36.19% of them were cancelled. The most prominent cancellation rates appeared in Non Refund bookings (99.19%), Group bookings (62.30%), and reservations created at least 366 days before arrival (77.63%). City Hotel also recorded a greater cancellation rate than Resort Hotel, at 41.32% compared with 26.29%.

Deposit classification appears to influence the observed relationship between booking lead time and cancellation. When the analysis is restricted to No Deposit reservations, the difference between lead-time groups becomes less pronounced. A similar pattern appears in travel-agent channels: Online TA and Offline TA/TO have close overall cancellation rates, but their rates differ by 16.54 percentage points when considering No Deposit bookings only.

One hypothesis was independently tested against 2017 arrival records and received a VALIDATED outcome. Among No Deposit bookings, reservations made more than 90 days before arrival had a cancellation rate 20.82 percentage points above the rate for reservations made 0–30 days ahead. The remaining findings are classified as EXPLORATORY.

## 1. Business Context and Research Objective

- **Business stakeholder:** The Revenue Manager at Hotel Insight Group, a fictional hotel business, requested an investigation into the problem of booking cancellations, stating: "Cancellations are hurting us. Fix it!"
- **Business decision:** Determine which booking categories should receive greater attention during the next season through possible actions such as reconfirmation calls, deposit requirements, or more restrictive cancellation terms.
- **Main performance measure:** Cancellation rate, defined as the number of bookings with `is_canceled = 1` divided by the total number of bookings in the corresponding category. Each reported rate is accompanied by its sample size. Both cancelled reservations and no-shows are included in the target outcome.
- **Additional measure:** The median lead time of cancelled reservations compared with reservations that were retained.
- **Study boundaries:** Findings Q1–Q5 were developed using arrivals from 2015 and 2016, representing 78,703 observations. The 2017 arrival records were kept separate for the Q6 validation exercise, following the predefined approach in `analysis_plan.md`.

## 2. Dataset Description

- **Origin:** Hotel Booking Demand dataset, made available through TidyTuesday on 2020-02-11. Its original source is the research published by Antonio, Almeida and Nunes (2019).
- **Dataset coverage:** Reservation records for two hotels in Portugal, with arrival dates ranging from July 2015 through August 2017.
- **Original size:** 119,390 records across 32 variables.
- **Cancellation rate before and after duplicate removal:** The complete dataset has a cancellation rate of 37.04% across 119,390 rows. After removing exact duplicate records, the rate becomes 27.49% across 87,396 rows.

### Data Quality Review and Treatment

The following data checks are implemented in `data_audit.py` and subsequently used by `evidence.py`.

| Data issue | Number of affected rows | Treatment | Explanation |
|---|---:|---|---|
| Text NULL values in `agent`, `company`, and `country` | 16,340 / 112,593 / 488 | Retained | These missing entries represent the absence of an agent or company, or an unidentified country. These variables are not used as the main analysis groups. |
| Text NA values in `children` | 4 | Rows retained | These are genuine missing observations. The `children` field does not contribute to the cancellation-rate calculations. |
| Exact duplicate records | 31,994 | Retained and assessed separately | No booking identifier is available to determine whether identical records represent separate reservations. Duplicate rows are particularly concentrated in Groups and Offline TA/TO. |
| `lead_time` values above the upper fence of 371 days | 1,756 | Retained | Reservations made as far as two years ahead are plausible and relevant to the research objective. Their cancellation rate is 77.56%. |
| `adr` value of 5,400 | 1 | Retained, with sensitivity analysis | This observation is likely the result of an entry mistake. The median remains 89, while skewness falls from 17.59 to 0.98 after excluding it. Additional details are available in `daily_rate_distribution_diagnostics.png`. |
| Leakage-related variables | 6 columns | Excluded | These variables either disclose the final booking outcome or contain information recorded after the outcome becomes known. |
| `market_segment` category named Undefined | 2 | Flagged | This category contains fewer than 100 reservations, so it is not included in the chi-square interpretation. |

For the 2015–2016 exploration sample, the cancellation rate is 36.19% when duplicate rows are retained. Removing duplicates reduces it to 24.97% across 55,704 records.

### Variables Excluded to Prevent Data Leakage

Six variables were removed from the analysis because they reveal the booking outcome directly or contain information that would not be available before that outcome:

- `reservation_status`: Specifies the final status of a reservation.
- `reservation_status_date`: Contains the date on which a cancelled reservation was recorded as cancelled.
- `assigned_room_type`: Represents the room allocated at check-in.
- `required_car_parking_spaces`: Records parking requirements at arrival. All 7,416 reservations with a parking space remained uncancelled.
- `booking_changes`: Counts booking modifications made up to check-in or cancellation.
- `total_of_special_requests`: Counts special requests submitted up to check-in or cancellation.

![Booking counts by category](figures/booking_mix_category_overview.png)

## 3. Analytical Findings

### Finding 1: City Hotel Records Higher Cancellation Rates Than Resort Hotel Across All Months

- **Classification:** EXPLORATORY

**Supporting results:**

- **Overall cancellation rate:** 36.19% (95% CI: 35.85%–36.52%, n = 78,703).
- **City Hotel:** 41.32% (95% CI: 40.89%–41.74%, n = 51,822).
- **Resort Hotel:** 26.29% (95% CI: 25.77%–26.82%, n = 26,881).
- **Interval verification:** Wald confidence intervals were checked against Wilson and exact confidence interval methods. The results agree to two decimal places.
- **Monthly pattern:** City Hotel has a greater cancellation rate than Resort Hotel in each of the 12 observed months.
- **Seasonal pattern:** Summer arrivals (June–August) have a cancellation rate of 38.33% (n = 21,592), whereas winter arrivals (December–February) have a rate of 33.01% (n = 12,919).

**Related visualizations:** `hotel_deposit_customer_rate_matrix.png` and `monthly_hotel_cancellation_comparison.png`.

**Implementation:** `evidence.py`, sections 4 and 7.

**Interpretation limitation:** January through June observations are available from 2016 only. In addition, the two hotel types have different distributions of booking segments. Therefore, the observed cancellation gap should not be treated as the independent effect of hotel type.

![Monthly cancellation rates by hotel](figures/monthly_hotel_cancellation_comparison.png)

![Cancellation rates across hotel, deposit and customer categories](figures/hotel_deposit_customer_rate_matrix.png)

### Finding 2: Longer Booking Lead Times Are Associated With Greater Cancellation Rates

- **Classification:** EXPLORATORY

**Supporting results:**

- **Lead-time categories:** The cancellation rate rises from 9.99% for reservations made 0–7 days before arrival (n = 13,925) to 77.63% for reservations created 366 days or more in advance (n = 1,784).
- **Median lead time:** Cancelled reservations have a median lead time of 113 days (bootstrap 95% CI: 111–114, n = 28,479). For bookings that were not cancelled, the median is 41 days (95% CI: 40–42, n = 50,224).
- **Bootstrap settings:** The median comparison uses 5,000 resamples with random seed 42. An interval based on order statistics produces identical bounds.
- **Distribution characteristics:** Lead time has a right-skewed distribution. Its median is 65 days, its mean is 101.3 days, and its skewness is 1.28. For this reason, the median provides the main comparison measure.

**Related visualizations:** `booking_window_cancellation_gradient.png`, `lead_time_bootstrap_comparison.png`, `booking_lead_time_distribution.png`, and the interactive dashboard `interactive_booking_window_dashboard.html`.

**Implementation:** `evidence.py`, sections 2, 4 and 7.

**Interpretation limitation:** Deposit type accounts for part of the observed relationship, as explained in Finding 3. When duplicate records are removed, the increase becomes less steep, moving from 8.59% to 41.84%.

![Cancellation rates across lead-time groups](figures/booking_window_cancellation_gradient.png)

![Bootstrap comparison of median lead time](figures/lead_time_bootstrap_comparison.png)

![Lead-time distribution histogram and box plot](figures/booking_lead_time_distribution.png)

### Finding 3: Deposit Type May Confound the Relationship Between Lead Time and Cancellation

- **Classification:** EXPLORATORY

**Supporting results:**

- **Non Refund reservations:** The cancellation rate reaches 99.19% (n = 10,461), compared with 26.57% among No Deposit reservations (n = 68,107).
- **Distribution across booking windows:** Non Refund reservations make up only 0.6% of the 0–7 day lead-time group, but account for 70.6% of the 366+ day group.
- **Comparison within No Deposit bookings:** The cancellation-rate gap between the 181–365 day group and the 0–7 day group falls from 47.7 to 26.5 percentage points. For bookings made 366 days or more ahead, the cancellation rate falls from 77.6% overall to 23.9% within No Deposit bookings (n = 522). This suggests that controlling for deposit type reduces the observed lead-time association.

**Conditional probability results:**

- P(cancel | Non Refund) = 99.19%.
- P(Non Refund | cancel) = 36.43% (10,376 out of 28,479 cancelled reservations).
- Although almost all Non Refund reservations are cancelled, this category represents only 13.3% of all bookings. As a result, the larger No Deposit category still contributes most of the cancellations.

**Related visualizations:** `deposit_group_lead_time_effect.png` and `hotel_deposit_customer_rate_matrix.png`.

**Implementation:** `evidence.py`, sections 5 and 6.

**Interpretation limitation:** The available records do not explain the reasons behind the unusually high Non Refund cancellation rate. Refundable bookings are limited to 135 observations, which is insufficient for dependable comparisons across lead-time categories.

![Lead-time cancellation patterns within deposit categories](figures/deposit_group_lead_time_effect.png)

### Finding 4: Groups Has the Highest Cancellation Rate Among Market Segments

- **Classification:** EXPLORATORY
- **Statistical method:** Chi-square test of independence applied to category frequencies. The null hypothesis assumes that the two categorical variables are independent. The significance threshold was set in advance at alpha = 0.05.

**Supporting results:**

- **Highest cancellation rate:** Groups, with 62.30% (n = 13,957).
- **Lowest cancellation rate:** Complementary, with 11.72% (n = 529).
- **Difference between the two categories:** 50.6 percentage points (95% CI: 47.7–53.4).
- **Statistical test:** Chi-square = 6541.2, degrees of freedom = 6, p < 1e-300, and Cramer's V = 0.288.
- **Minimum expected frequency:** 46.0.

**Related visualization:** `market_channel_cancellation_profile.png`.

**Implementation:** `evidence.py`, sections 4 and 8.

**Interpretation limitation:** Market segments also vary in their deposit arrangements and booking lead times. Given the large sample of 78,703 reservations, even relatively small differences can produce statistically significant results. The 50.6 percentage-point difference is therefore important when assessing practical relevance.

![Cancellation rates by market segment](figures/market_channel_cancellation_profile.png)

### Finding 5: Online and Offline Travel-Agent Channels Have Comparable Overall Rates but Different Results Within No Deposit Bookings

- **Classification:** EXPLORATORY
- **Statistical method:** Two-sided two-proportion z-test for equality of cancellation rates, using a predefined significance level of alpha = 0.05.

**Supporting results:**

- **Online TA overall rate:** 33.94% (n = 33,826).
- **Offline TA/TO overall rate:** 34.48% (n = 18,552).
- **Difference:** -0.54 percentage points (95% CI: -1.39 to 0.31).
- **Test output:** z = -1.240, p = 0.2150. The null hypothesis is not rejected.
- **Independent cross-check:** A 2×2 chi-square test without continuity correction returns 1.538, matching the squared z-statistic.
- **Permutation procedure:** With 5,000 random shuffles, seed 42 produces p = 0.2166, while seed 7 produces p = 0.2272.
- **Within the No Deposit category:** Online TA records a 33.85% cancellation rate (n = 33,775), compared with 17.31% for Offline TA/TO (n = 14,694). The difference is 16.54 percentage points (95% CI: 15.74–17.33).
- **Deposit composition:** Non Refund bookings represent 20.78% of Offline TA/TO reservations, compared with only 0.15% of Online TA reservations.

**Related visualization:** `agent_channel_deposit_comparison.png`.

**Implementation:** `evidence.py`, sections 6 and 8.

**Interpretation limitation:** This comparison was discovered and evaluated using the same dataset. It has not yet been tested against an independent set of new reservations.

![Online and offline travel-agent channels by deposit type](figures/agent_channel_deposit_comparison.png)

### Finding 6: No Deposit Reservations Made More Than 90 Days Ahead Show Higher Cancellation Rates in the 2017 Validation Sample

- **Classification:** VALIDATED

**Hypothesis definition:** The hypothesis was established using 2015–2016 observations before any 2017 records were examined. It uses a one-sided two-proportion z-test, with alpha = 0.05 and a minimum required effect of 5 percentage points. The comparison is restricted to No Deposit reservations arriving between January and August. It compares bookings created more than 90 days ahead with those made 0–30 days before arrival.

**Supporting results:**

- **2016 comparison using matching months:** Reservations made more than 90 days in advance have a cancellation rate of 30.05% (n = 11,710), compared with 17.74% for bookings made 0–30 days ahead (n = 12,332). The difference is 12.31 percentage points.
- **2017 holdout results:** The corresponding cancellation rates are 39.52% (n = 16,176) and 18.70% (n = 11,954).
- **Holdout difference:** 20.82 percentage points (95% CI: 19.79–21.85).
- **Statistical test:** z = 37.43, p = 5.78e-307.

**Related visualization:** `temporal_holdout_validation.png`.

**Implementation:** `evidence.py`, section 9.

**Interpretation limitation:** The validation sample contains arrivals from January through August 2017 only. The difference increased from 12.31 percentage points in 2016 to 20.82 percentage points in 2017. Thus, the direction of the association is consistent, but its magnitude varies between years.

![Temporal holdout validation results](figures/temporal_holdout_validation.png)

### Hypotheses Proposed by the AI Assistant

The AI assistant generated five potential hypotheses using only the dataset schema and summary statistics. Their evaluation and supporting explanations are documented in `ai_log.md` and `findings_log.csv`.

- **Supported:** S1 (lead time) and S5 (hotel and market segment).
- **Retained as exploratory after rewording:** S3 (previous cancellations).
- **Rejected:** S2 (deposits) and S4 (parking and special requests). S2 conflicts with the observed 99.19% cancellation rate among Non Refund bookings. S4 relies on variables that introduce data leakage.

## 4. Study Limitations

- **Geographic and time coverage:** This is an observational dataset covering two hotels in Portugal between 2015 and 2017. The analysis identifies characteristics associated with cancellations, but it does not establish their causes or measure the impact of specific business interventions. The findings may not transfer directly to other hotels or present-day markets.
- **Unavailable business information:** The dataset does not include the financial cost of cancellations or the reasons guests cancel their reservations. Consequently, the analysis cannot quantify cancellation-related financial losses or explain guest behaviour.
- **Uncertain duplicate records:** No unique booking identifier is available to confirm whether the 31,994 identical rows are separate bookings. The records are retained, and a sensitivity analysis is provided. After duplicate removal, the exploration cancellation rate changes from 36.19% to 24.97%.
- **Holdout period:** The independent 2017 validation covers January–August arrivals only. Seasonal variation may influence the observed validation results.
- **Statistical versus practical significance:** A large sample can make small differences statistically significant. Percentage-point gaps and effect sizes are therefore considered when interpreting the business relevance of the results.
- **Excluded information:** The six leakage-related fields might appear useful for prediction, but they contain outcome information or details recorded after the booking result. Including them would compromise the validity of the analysis.

## 5. Recommended Follow-up Investigations

The following actions are proposed as additional verification work, rather than immediate changes to hotel policy.

1. **Obtain unique booking identifiers:** Ask the hotels to provide booking IDs to determine whether the 31,994 identical records represent separate reservations. Recalculate the cancellation statistics after resolving the duplicate-record uncertainty.
2. **Review Non Refund booking records:** Investigate how these reservations are created and recorded. In particular, determine whether they include group allocations or tour-operator blocks that may later be released. This should be understood before relying on the 99.19% cancellation rate when considering policy changes.
3. **Collect cancellation-cost information:** Request financial data related to cancelled bookings so that the business can prioritise categories based on their economic impact rather than cancellation frequency alone.
4. **Repeat the analysis on later arrivals:** Evaluate Findings 1–5 using 2017 and subsequent arrival records over comparable months. These findings should retain their EXPLORATORY status until they receive independent confirmation.
5. **Evaluate reconfirmation calls through an experiment:** Select No Deposit bookings made more than 90 days before arrival and randomly divide them into two groups. Contact one group with reconfirmation calls and leave the other group as a comparison group. Then measure the difference in cancellation rates.

## 6. Reproduction Instructions

The analysis can be regenerated by following these steps.

### Step 1: Install the required packages

Open a terminal in the project directory and install the dependencies listed in `requirements.txt`:

```bash
pip install -r requirements.txt
```

### Step 2: Execute the analysis

Run the main Python script:

```bash
python evidence.py
```

The script uses the audit functions defined in `data_audit.py`, performs the data-quality checks, rebuilds the analysis figures and interactive dashboard inside `figures/`, and exports the evidence register and findings files.

### Step 3: Verify the generated results

Compare the terminal output with the figures and statistics documented in this report. One of the expected checks is the following definition calculation:

```text
Definition check: 28479 / 78703 = 36.1854%
```

The 2017 holdout analysis should also continue to produce the `VALIDATED` classification.

Randomised procedures use fixed seeds to support reproducibility, including seed 42 wherever specified in the analysis.