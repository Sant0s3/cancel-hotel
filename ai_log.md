# AI log: hypotheses from an AI assistant, checked against the data

## Summary

A general-purpose AI chat assistant suggested five hypotheses about which hotel bookings cancel more often. It saw only the column names, types and `describe()` summaries printed by `evidence.py` (section 11), and no booking rows. Each suggestion was recomputed in `evidence.py` before it got a verdict, and the results were saved in `analysis_evidence_register.csv`.

| ID | Suggestion | Verdict |
|---|---|---|
| S1 | Bookings made further in advance cancel more often | **supported** |
| S2 | Bookings without a deposit cancel more often than bookings with a deposit | **rejected** |
| S3 | Previous cancellers cancel again; repeat guests cancel less | **exploratory** |
| S4 | Special requests or parking go with fewer cancellations, because these guests are committed | **rejected** |
| S5 | City Hotel and Online TA bookings cancel more than Resort Hotel and Direct bookings | **supported** |

The assistant warned that deposit type and market segment may be related. That turned out to matter, and it is the confounder check in `evidence.py`. No sentence from the reply went into `EDA_REPORT.md` without being checked against the data first.

## How each suggestion was checked

1. **Columns:** do they exist, and are they suitable? A column that records the outcome cannot explain it.
2. **Numbers:** do the cancellation rates and group sizes support the suggestion?
3. **Wording:** does the claim go beyond what the data can show?

Numbers come from the 2015–2016 exploration set (n = 78,703) unless stated otherwise.

## Results

### S1. Lead time: supported

- **Columns:** pass.
- **Numbers:** the cancellation rate is 9.99% at 0–7 days (n = 13,925) and 77.63% at 366+ days (n = 1,784). Inside No Deposit, the gap between 181–365 and 0–7 days shrinks from 47.7 to 26.5 pp. Confirmed on the 2017 holdout: +20.82 pp (n = 28,130).
- **Wording:** pass, association only.

### S2. Deposit type: rejected

- **Columns:** pass.
- **Numbers:** fail. Non Refund bookings cancel far more often, not less.

| Deposit type | n | Cancellation rate |
|---|---:|---:|
| No Deposit | 68,107 | 26.57% |
| Non Refund | 10,461 | 99.19% |
| Refundable | 135 | 7.41% |

- **Wording:** fail. "A deposit gives a reason to keep the booking" is a reason the data cannot check.

### S3. Booking history: exploratory

- **Columns:** pass.
- **Numbers:**

| Group | n | Cancellation rate |
|---|---:|---:|
| Previous cancellations greater than 0 | 6,206 | 94.97% |
| No previous cancellations | 72,497 | 31.15% |
| Previous cancellations greater than 0, No Deposit only | 2,560 | 87.81% |
| No previous cancellations, No Deposit only | 65,547 | 24.17% |
| Repeated guest | 2,419 | 20.13% |
| Not a repeated guest | 76,284 | 36.69% |

58.7% of bookings with previous cancellations are Non Refund.

- **Wording:** reworded. "Guests" became "bookings", because there is no guest ID to follow a person.

### S4. Special requests and parking: rejected

- **Columns:** fail. Both columns are excluded as leakage.
- **Numbers:** not tested as an explanation. 5,210 bookings have a parking space and none are cancelled (n = 78,703), which suggests the column is filled in at arrival.
- **Wording:** fail. "Because they are committed" is a causal claim.

### S5. Hotel and market segment: supported

- **Columns:** pass.
- **Numbers:**

| Comparison | Higher group | Lower group |
|---|---|---|
| Hotel | City 41.32% (n = 51,822) | Resort 26.29% (n = 26,881) |
| Segment | Online TA 33.94% (n = 33,826) | Direct 15.27% (n = 7,977) |
| Segment, inside City Hotel | Online TA 34.82% | Direct 18.19% |
| Segment, inside Resort Hotel | Online TA 32.15% | Direct 12.75% |

- **Wording:** pass, association only.

## Appendix A: prompt

Exactly as printed by `evidence.py`, section 11.

## Appendix B: reply

Copied without edits.

Here are five hypotheses you can check with the columns listed.

**1. Bookings made further in advance cancel more often.**

Columns: `lead_time`, `is_canceled`.

Chart: cancellation rate by lead-time bins (for example 0-7, 8-30, 31-90, 91-180, 181-365, 365+ days) as a bar chart. With a median lead time of 65 days and a maximum of 737, there is a wide range to compare.

**2. Bookings without a deposit cancel more often than bookings with a deposit.**

Columns: `deposit_type`, `is_canceled`.

Chart: bar chart of the cancellation rate for No Deposit, Non Refund and Refundable. A deposit, especially a non-refundable one, gives the guest a financial reason to keep the booking.

**3. Guests with a history of cancelling are more likely to cancel again, and repeat guests are less likely to cancel.**

Columns: `previous_cancellations`, `is_repeated_guest`, `is_canceled`.

Chart: cancellation rate for bookings with 0 previous cancellations against 1 or more, and for repeated against first-time guests, side by side.

**4. Guests who make special requests or need a parking space cancel less often, because these requests show they are committed to the stay.**

Columns: `total_of_special_requests`, `required_car_parking_spaces`, `is_canceled`.

Chart: cancellation rate by number of special requests (0, 1, 2, 3+), and by whether a parking space was requested.

**5. City Hotel bookings and Online TA bookings cancel more than Resort Hotel bookings and Direct bookings.**

Columns: `hotel`, `market_segment`, `is_canceled`.

Chart: grouped bar chart of the cancellation rate by `market_segment`, with one bar per hotel.

Keep in mind that these are associations in historical data: compare the rates with the group sizes, and check whether one pattern is explained by another (for example, deposit type and market segment may be related).