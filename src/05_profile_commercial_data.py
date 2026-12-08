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
    usecols=["order_id", "order_item_id", "price", "freight_value"],
    low_memory=False,
)

# Verify the expected data grain.
if not orders["order_id"].is_unique:
    raise ValueError("order_id is not unique in the orders table.")

duplicate_item_keys = int(
    items.duplicated(["order_id", "order_item_id"]).sum()
)

# Attach order status to each item. The validation protects against
# accidentally multiplying item rows if orders contains duplicate IDs.
items_with_status = items.merge(
    orders,
    on="order_id",
    how="left",
    validate="many_to_one",
    indicator=True,
)

unmatched_item_rows = int(
    items_with_status["_merge"].eq("left_only").sum()
)

matched_items = items_with_status.loc[
    items_with_status["_merge"].eq("both")
].copy()

order_counts = (
    orders.groupby("order_status", dropna=False)
    .agg(total_orders=("order_id", "nunique"))
    .reset_index()
)

item_summary = (
    matched_items.groupby("order_status", dropna=False)
    .agg(
        item_lines=("order_item_id", "size"),
        orders_with_items=("order_id", "nunique"),
        recorded_item_price_value=("price", "sum"),
        recorded_freight_value=("freight_value", "sum"),
    )
    .reset_index()
)

summary = order_counts.merge(
    item_summary,
    on="order_status",
    how="left",
    validate="one_to_one",
)

for column in ["item_lines", "orders_with_items"]:
    summary[column] = summary[column].fillna(0).astype(int)

for column in ["recorded_item_price_value", "recorded_freight_value"]:
    summary[column] = summary[column].fillna(0)

summary["orders_without_item_records"] = (
    summary["total_orders"] - summary["orders_with_items"]
)

summary = summary.sort_values("total_orders", ascending=False)

print("=== Data-grain and join checks ===")
print(f"Orders: {len(orders):,}")
print(f"Unique order IDs: {orders['order_id'].nunique():,}")
print(f"Order-item rows: {len(items):,}")
print(f"Duplicate order_id + order_item_id keys: {duplicate_item_keys:,}")
print(f"Item rows without a matching order: {unmatched_item_rows:,}")

print("\n=== Item values by order status ===")
print(summary.to_string(index=False))

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
output_file = REPORTS_DIR / "commercial_status_profile.csv"
summary.to_csv(output_file, index=False)

print(f"\nSaved report: {output_file}")

