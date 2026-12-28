
from pathlib import Path

import pandas as pd


# ============================================================
# Configuration
# ============================================================

SOURCE_FILE = Path(__file__).resolve().parent / "data" / "hotels.csv"

MONTH_LABELS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)

MISSING_VALUE_FIELDS = ["agent", "company", "country", "children"]

CATEGORY_FIELDS = [
    "hotel",
    "deposit_type",
    "market_segment",
    "customer_type",
]

MINIMUM_GROUP_SIZE = 100

pd.set_option("display.width", 140)
pd.set_option("display.max_columns", 40)


# ============================================================
# Data access and reusable calculations
# ============================================================

def load_records():
    """Read the hotel booking dataset into a DataFrame."""
    return pd.read_csv(SOURCE_FILE, low_memory=False)


def calculate_group_rates(data, category):
    """Return booking totals, cancellation totals, and percentages."""
    result = (
        data.groupby(category)["is_canceled"]
        .agg(
            total_bookings="count",
            total_cancellations="sum",
            cancellation_rate="mean",
        )
    )

    result["cancellation_rate"] = (
        result["cancellation_rate"] * 100
    ).round(2)

    return result


def month_label(value):
    """Convert a YYYYMM integer into a readable month and year."""
    year, month = divmod(int(value), 100)
    return f"{MONTH_LABELS[month - 1]} {year}"


# ============================================================
# Dataset structure
# ============================================================

def inspect_structure(data):
    print("=== HOTEL BOOKING DATASET OVERVIEW ===")
    print(f"Dataset dimensions: {data.shape[0]} rows × {data.shape[1]} columns")

    print("\nColumn data types:")
    print(data.dtypes.to_string())


# ============================================================
# Missing-value investigation
# ============================================================

def inspect_missing_values(data):
    print("\nMissing-value totals:")

    missing_totals = data.isna().sum()
    missing_totals = missing_totals[missing_totals > 0]

    print(missing_totals.to_string())

    # Read the original text to distinguish NULL, NA, and empty cells.
    original_data = pd.read_csv(
        SOURCE_FILE,
        dtype=str,
        keep_default_na=False,
    )

    print("\nOriginal missing-value representations:")

    for field in MISSING_VALUE_FIELDS:
        values = original_data[field]

        null_total = (values == "NULL").sum()
        na_total = (values == "NA").sum()
        empty_total = (values == "").sum()

        print(
            f"  {field}: "
            f"NULL={null_total}, "
            f"NA={na_total}, "
            f"empty={empty_total}"
        )

    undefined_meal_count = (data["meal"] == "Undefined").sum()

    print(
        "  meal: Undefined =",
        undefined_meal_count,
        "(classified as SC: no meal)",
    )


# ============================================================
# Duplicate and date coverage checks
# ============================================================

def inspect_duplicates_and_period(data):
    duplicate_total = data.duplicated().sum()
    duplicate_fraction = duplicate_total / len(data)

    print(
        "\nRepeated records:",
        f"{duplicate_total} ({duplicate_fraction:.1%})",
    )

    month_lookup = {
        label: position
        for position, label in enumerate(MONTH_LABELS, start=1)
    }

    arrival_codes = (
        data["arrival_date_year"] * 100
        + data["arrival_date_month"].map(month_lookup)
    )

    first_arrival = month_label(arrival_codes.min())
    last_arrival = month_label(arrival_codes.max())

    print(f"Arrival period: {first_arrival} through {last_arrival}")

    annual_totals = (
        data["arrival_date_year"]
        .value_counts()
        .sort_index()
        .to_dict()
    )

    print("Records by arrival year:", annual_totals)


# ============================================================
# Cancellation analysis
# ============================================================

def inspect_cancellation_patterns(data):
    record_count = len(data)
    cancelled_count = data["is_canceled"].sum()
    cancellation_fraction = data["is_canceled"].mean()

    print(
        f"\nOverall cancellation percentage: {cancellation_fraction:.2%} "
        f"({cancelled_count} out of {record_count})"
    )

    print("\nCancellation breakdown by hotel:")
    print(calculate_group_rates(data, "hotel").to_string())

    # Compare the original dataset with its unique records.
    unique_data = data.drop_duplicates()

    unique_rate = unique_data["is_canceled"].mean()

    print("\nEffect of duplicate records on the overall rate:")
    print(f"  Original records: {cancellation_fraction:.2%} (n={record_count})")
    print(f"  Unique records:   {unique_rate:.2%} (n={len(unique_data)})")

    unique_hotel_rates = calculate_group_rates(unique_data, "hotel")

    print("\nHotel-level results after removing duplicates:")
    print(unique_hotel_rates.add_suffix("_unique").to_string())

    duplicate_segments = (
        data.loc[data.duplicated(), "market_segment"]
        .value_counts(normalize=True)
    )

    print("\nMost frequent market segments among duplicate copies:")
    print(duplicate_segments.round(3).head(3).to_string())

    selected_segment_share = duplicate_segments[
        ["Groups", "Offline TA/TO"]
    ].sum()

    print(
        "Combined Groups and Offline TA/TO share:",
        f"{selected_segment_share:.1%}",
    )


# ============================================================
# Potential target leakage
# ============================================================

def inspect_outcome_related_fields(data):
    print("\nOutcome-related field inspection:")

    status_table = pd.crosstab(
        data["reservation_status"],
        data["is_canceled"],
    )

    print(status_table.to_string())

    parking_records = data["required_car_parking_spaces"] > 0

    print(
        f"Bookings with parking: {parking_records.sum()}, "
        f"cancelled bookings: "
        f"{data.loc[parking_records, 'is_canceled'].sum()}"
    )

    room_mismatch = (
        data["assigned_room_type"] != data["reserved_room_type"]
    )

    mismatch_rate = data.loc[
        room_mismatch, "is_canceled"
    ].mean()

    matching_rate = data.loc[
        ~room_mismatch, "is_canceled"
    ].mean()

    print(
        f"Assigned and reserved rooms differ: "
        f"{mismatch_rate:.2%} (n={room_mismatch.sum()})"
    )

    print(
        f"Assigned and reserved rooms match: "
        f"{matching_rate:.2%} (n={(~room_mismatch).sum()})"
    )


# ============================================================
# Group-size checks
# ============================================================

def inspect_category_sizes(data):
    deposit_counts = data["deposit_type"].value_counts().to_dict()

    print("\nDeposit category counts:", deposit_counts)

    print(
        f"Categories containing fewer than {MINIMUM_GROUP_SIZE} records:"
    )

    for field in CATEGORY_FIELDS:
        counts = data[field].value_counts()

        smaller_categories = counts[
            counts < MINIMUM_GROUP_SIZE
        ].to_dict()

        print(f"  {field}: {smaller_categories or 'none'}")


# ============================================================
# Run all checks
# ============================================================

def run_audit():
    dataset = load_records()

    audit_sections = [
        inspect_structure,
        inspect_missing_values,
        inspect_duplicates_and_period,
        inspect_cancellation_patterns,
        inspect_outcome_related_fields,
        inspect_category_sizes,
    ]

    for audit_step in audit_sections:
        audit_step(dataset)


if __name__ == "__main__":
    run_audit()
