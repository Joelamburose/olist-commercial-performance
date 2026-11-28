from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_DIR / "data" / "raw" / "olist"

items = pd.read_csv(
    DATA_DIR / "olist_order_items_dataset.csv",
    usecols=["order_id", "price"],
)

orders = pd.read_csv(
    DATA_DIR / "olist_orders_dataset.csv",
    usecols=["order_id", "customer_id", "order_status"],
)

customers = pd.read_csv(
    DATA_DIR / "olist_customers_dataset.csv",
    usecols=["customer_id", "customer_state"],
)

# Sum in cents to avoid floating-point rounding affecting the result.
items["price_cents"] = (
    pd.to_numeric(items["price"], errors="raise") * 100
).round().astype("int64")

item_orders = items.merge(
    orders,
    on="order_id",
    how="left",
    validate="many_to_one",
)

if item_orders["order_status"].isna().any():
    raise ValueError("Some item rows did not match an order.")

delivered = item_orders.loc[
    item_orders["order_status"].eq("delivered")
].merge(
    customers,
    on="customer_id",
    how="left",
    validate="many_to_one",
)

if delivered["customer_state"].isna().any():
    raise ValueError("Some delivered item rows did not match a customer state.")

by_state = (
    delivered.groupby("customer_state")
    .agg(
        item_value_cents=("price_cents", "sum"),
        delivered_orders=("order_id", "nunique"),
    )
    .sort_values("item_value_cents", ascending=False)
)

print("Delivered item-value proxy by customer state:")
for state, row in by_state.iterrows():
    amount = int(row["item_value_cents"]) / 100
    orders_count = int(row["delivered_orders"])
    print(f"{state}: R${amount:,.2f} | {orders_count:,} delivered orders")

total_cents = int(delivered["price_cents"].sum())
print(f"\nAll-state delivered item-value proxy: R${total_cents / 100:,.2f}")
print(
    f"PR exact amount: "
    f"R${int(by_state.loc['PR', 'item_value_cents']) / 100:,.2f}"
)
