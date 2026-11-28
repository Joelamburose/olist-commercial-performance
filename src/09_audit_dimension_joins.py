from pathlib import Path

import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_DIR / "data" / "raw" / "olist"
REPORTS_DIR = PROJECT_DIR / "reports"

items = pd.read_csv(
    RAW_DIR / "olist_order_items_dataset.csv",
    usecols=["order_id", "order_item_id", "product_id", "seller_id"],
    low_memory=False,
)

orders = pd.read_csv(
    RAW_DIR / "olist_orders_dataset.csv",
    usecols=["order_id", "customer_id", "order_status"],
    low_memory=False,
)

customers = pd.read_csv(
    RAW_DIR / "olist_customers_dataset.csv",
    usecols=["customer_id", "customer_state"],
    low_memory=False,
)

products = pd.read_csv(
    RAW_DIR / "olist_products_dataset.csv",
    usecols=["product_id", "product_category_name"],
    low_memory=False,
)

sellers = pd.read_csv(
    RAW_DIR / "olist_sellers_dataset.csv",
    usecols=["seller_id", "seller_state"],
    low_memory=False,
)

translations = pd.read_csv(
    RAW_DIR / "product_category_name_translation.csv",
    usecols=["product_category_name", "product_category_name_english"],
    low_memory=False,
)

# Each table on the right side of our joins should have a unique key.
key_checks = [
    ("orders", orders, "order_id"),
    ("customers", customers, "customer_id"),
    ("products", products, "product_id"),
    ("sellers", sellers, "seller_id"),
    ("category translations", translations, "product_category_name"),
]

print("=== Dimension key checks ===")
for name, table, key in key_checks:
    duplicates = int(table[key].duplicated().sum())
    null_keys = int(table[key].isna().sum())
    print(
        f"{name}: duplicate keys={duplicates:,}; null keys={null_keys:,}"
    )

    if duplicates or null_keys:
        raise ValueError(
            f"{name} does not have a clean, unique {key} key."
        )

# Validate that each many-to-one join does not multiply item rows.
items_orders = items.merge(
    orders,
    on="order_id",
    how="left",
    validate="many_to_one",
    indicator="_order_match",
)

items_customers = items_orders.merge(
    customers,
    on="customer_id",
    how="left",
    validate="many_to_one",
    indicator="_customer_match",
)

items_products = items.merge(
    products,
    on="product_id",
    how="left",
    validate="many_to_one",
    indicator="_product_match",
)

items_categories = items_products.merge(
    translations,
    on="product_category_name",
    how="left",
    validate="many_to_one",
    indicator="_translation_match",
)

items_sellers = items.merge(
    sellers,
    on="seller_id",
    how="left",
    validate="many_to_one",
    indicator="_seller_match",
)

checks = [
    (
        "Items -> orders",
        len(items),
        int(items_orders["_order_match"].eq("both").sum()),
        int(items_orders["_order_match"].eq("left_only").sum()),
    ),
    (
        "Items -> customers via orders",
        len(items),
        int(items_customers["_customer_match"].eq("both").sum()),
        int(items_customers["_customer_match"].eq("left_only").sum()),
    ),
    (
        "Items -> products",
        len(items),
        int(items_products["_product_match"].eq("both").sum()),
        int(items_products["_product_match"].eq("left_only").sum()),
    ),
    (
        "Items -> sellers",
        len(items),
        int(items_sellers["_seller_match"].eq("both").sum()),
        int(items_sellers["_seller_match"].eq("left_only").sum()),
    ),
]

category_present = items_categories["product_category_name"].notna()
category_translated = items_categories["_translation_match"].eq("both")

checks.append(
    (
        "Nonblank categories -> English translation",
        int(category_present.sum()),
        int((category_present & category_translated).sum()),
        int((category_present & ~category_translated).sum()),
    )
)

report = pd.DataFrame(
    checks,
    columns=["relationship", "rows_checked", "matched_rows", "unmatched_rows"],
)

print("\n=== Join coverage ===")
print(report.to_string(index=False))

print(
    "\nItem rows without a product category: "
    f"{int(items_products['product_category_name'].isna().sum()):,}"
)
print(
    "Item rows without a customer state: "
    f"{int(items_customers['customer_state'].isna().sum()):,}"
)

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
output_file = REPORTS_DIR / "dimension_join_audit.csv"
report.to_csv(output_file, index=False)

print(f"\nSaved: {output_file}")
