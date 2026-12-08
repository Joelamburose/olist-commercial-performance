from pathlib import Path

import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_DIR / "data" / "raw" / "olist"
REPORTS_DIR = PROJECT_DIR / "reports"

orders = pd.read_csv(
    RAW_DIR / "olist_orders_dataset.csv",
    usecols=["order_id", "order_status"],
    low_memory=False,
)

items = pd.read_csv(
    RAW_DIR / "olist_order_items_dataset.csv",
    usecols=["order_id", "price", "freight_value"],
    low_memory=False,
)

payments = pd.read_csv(
    RAW_DIR / "olist_order_payments_dataset.csv",
    usecols=["order_id", "payment_value"],
    low_memory=False,
)

print("=== Amount-field checks ===")

for label, frame, column in [
    ("Item price", items, "price"),
    ("Recorded freight", items, "freight_value"),
    ("Payment value", payments, "payment_value"),
]:
    raw = frame[column]
    numeric = pd.to_numeric(raw, errors="coerce")
    unparseable = int((raw.notna() & numeric.isna()).sum())
    valid = numeric.dropna()

    print(
        f"{label}: missing={int(numeric.isna().sum()):,}, "
        f"unparseable={unparseable:,}, "
        f"negative={int((numeric < 0).sum()):,}, "
        f"zero={int((numeric == 0).sum()):,}, "
        f"min={valid.min():,.2f}, max={valid.max():,.2f}"
    )

    frame[column] = numeric

# Aggregate each detail table to one row per order before joining.
item_totals = (
    items.groupby("order_id", as_index=False)
    .agg(
        item_price_value=("price", "sum"),
        recorded_freight=("freight_value", "sum"),
    )
)

payment_totals = (
    payments.groupby("order_id", as_index=False)
    .agg(payment_total=("payment_value", "sum"))
)

# Each table on the right is now one row per order.
by_order = (
    orders.merge(
        item_totals,
        on="order_id",
        how="left",
        validate="one_to_one",
    )
    .merge(
        payment_totals,
        on="order_id",
        how="left",
        validate="one_to_one",
    )
)

delivered = by_order.loc[
    by_order["order_status"].eq("delivered")
].copy()

print("\n=== Delivered-order payment comparison ===")
print(f"Delivered orders: {len(delivered):,}")
print(
    "Without item totals: "
    f"{int(delivered['item_price_value'].isna().sum()):,}"
)
print(
    "Without payment totals: "
    f"{int(delivered['payment_total'].isna().sum()):,}"
)

complete = delivered.dropna(
    subset=["item_price_value", "recorded_freight", "payment_total"]
).copy()

complete["item_value_plus_freight"] = (
    complete["item_price_value"] + complete["recorded_freight"]
)
complete["payment_difference"] = (
    complete["payment_total"] - complete["item_value_plus_freight"]
)
complete["absolute_difference"] = complete["payment_difference"].abs()

print(f"Orders compared: {len(complete):,}")
print(
    "Item price + recorded freight total: "
    f"{complete['item_value_plus_freight'].sum():,.2f}"
)
print(f"Payment total: {complete['payment_total'].sum():,.2f}")
print(
    "Payment minus item/freight total: "
    f"{complete['payment_difference'].sum():,.2f}"
)
print(
    "Orders with an absolute difference over 0.01: "
    f"{int((complete['absolute_difference'] > 0.01).sum()):,}"
)

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
output_file = REPORTS_DIR / "delivered_payment_reconciliation.csv"

complete[
    [
        "order_id",
        "item_price_value",
        "recorded_freight",
        "payment_total",
        "payment_difference",
    ]
].to_csv(output_file, index=False)

print(f"\nSaved order-level comparison: {output_file}")

