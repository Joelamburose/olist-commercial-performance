from pathlib import Path

import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_DIR / "data" / "raw" / "olist"
PROCESSED_DIR = PROJECT_DIR / "data" / "processed"
REPORTS_DIR = PROJECT_DIR / "reports"


def read_csv(filename, usecols, dtype):
    return pd.read_csv(
        RAW_DIR / filename,
        usecols=usecols,
        dtype=dtype,
        low_memory=False,
    )


def parse_dates(frame, columns, table_name):
    for column in columns:
        original = frame[column]
        parsed = pd.to_datetime(original, errors="coerce")

        invalid = original.notna() & parsed.isna()
        if invalid.any():
            raise ValueError(
                f"{table_name}.{column} has "
                f"{int(invalid.sum())} unparseable nonblank dates."
            )

        frame[column] = parsed


def main():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    orders = read_csv(
        "olist_orders_dataset.csv",
        usecols=[
            "order_id",
            "customer_id",
            "order_status",
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ],
        dtype={
            "order_id": "string",
            "customer_id": "string",
            "order_status": "string",
        },
    )

    items = read_csv(
        "olist_order_items_dataset.csv",
        usecols=[
            "order_id",
            "order_item_id",
            "product_id",
            "seller_id",
            "shipping_limit_date",
            "price",
            "freight_value",
        ],
        dtype={
            "order_id": "string",
            "product_id": "string",
            "seller_id": "string",
        },
    )

    customers = read_csv(
        "olist_customers_dataset.csv",
        usecols=[
            "customer_id",
            "customer_unique_id",
            "customer_zip_code_prefix",
            "customer_city",
            "customer_state",
        ],
        dtype={
            "customer_id": "string",
            "customer_unique_id": "string",
            "customer_zip_code_prefix": "string",
            "customer_city": "string",
            "customer_state": "string",
        },
    )

    products = read_csv(
        "olist_products_dataset.csv",
        usecols=["product_id", "product_category_name"],
        dtype={
            "product_id": "string",
            "product_category_name": "string",
        },
    )

    translations = read_csv(
        "product_category_name_translation.csv",
        usecols=[
            "product_category_name",
            "product_category_name_english",
        ],
        dtype={
            "product_category_name": "string",
            "product_category_name_english": "string",
        },
    )

    sellers = read_csv(
        "olist_sellers_dataset.csv",
        usecols=[
            "seller_id",
            "seller_zip_code_prefix",
            "seller_city",
            "seller_state",
        ],
        dtype={
            "seller_id": "string",
            "seller_zip_code_prefix": "string",
            "seller_city": "string",
            "seller_state": "string",
        },
    )

    parse_dates(
        orders,
        [
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ],
        "orders",
    )
    parse_dates(items, ["shipping_limit_date"], "order_items")

    for column in ["price", "freight_value"]:
        items[column] = pd.to_numeric(items[column], errors="raise")

    if items[["price", "freight_value"]].isna().any().any():
        raise ValueError("Item price or freight contains missing values.")

    if (items[["price", "freight_value"]] < 0).any().any():
        raise ValueError("Item price or freight contains negative values.")

    # These prefixes are codes, so preserve them as text.
    customers["customer_zip_code_prefix"] = (
        customers["customer_zip_code_prefix"].str.zfill(5)
    )
    sellers["seller_zip_code_prefix"] = (
        sellers["seller_zip_code_prefix"].str.zfill(5)
    )

    # Use English category names where available.
    # Otherwise retain the original category; label missing categories.
    products = products.merge(
        translations,
        on="product_category_name",
        how="left",
        validate="many_to_one",
    )

    products["category_for_reporting"] = (
        products["product_category_name_english"]
        .combine_first(products["product_category_name"])
        .fillna("Uncategorized")
    )

    products["category_label_source"] = "Uncategorized"
    products.loc[
        products["product_category_name"].notna(),
        "category_label_source",
    ] = "Original category; no English translation"
    products.loc[
        products["product_category_name_english"].notna(),
        "category_label_source",
    ] = "English translation"

    # Add customer_id to each item while preserving one row per order item.
    items_with_customer = items.merge(
        orders[["order_id", "customer_id"]],
        on="order_id",
        how="left",
        validate="many_to_one",
        indicator=True,
    )

    if not items_with_customer["_merge"].eq("both").all():
        raise ValueError("Some item rows do not match an order.")

    fact_order_items = (
        items_with_customer.drop(columns="_merge")
        .rename(
            columns={
                "price": "item_price",
                "freight_value": "recorded_freight",
            }
        )
    )

    if len(fact_order_items) != len(items):
        raise ValueError("The order-item join changed the row count.")

    # Keep every order, including orders without item records.
    dim_orders = orders.drop(columns="customer_id").copy()

    dim_customers = customers.copy()
    dim_products = products[
        [
            "product_id",
            "product_category_name",
            "product_category_name_english",
            "category_for_reporting",
            "category_label_source",
        ]
    ].copy()
    dim_sellers = sellers.copy()

    tables = {
        "fact_order_items": (
            fact_order_items,
            ["order_id", "order_item_id"],
        ),
        "dim_orders": (dim_orders, ["order_id"]),
        "dim_customers": (dim_customers, ["customer_id"]),
        "dim_products": (dim_products, ["product_id"]),
        "dim_sellers": (dim_sellers, ["seller_id"]),
    }

    validation_rows = []

    # Check each table's key before saving.
    for table_name, (frame, key_columns) in tables.items():
        null_key_rows = int(frame[key_columns].isna().any(axis=1).sum())
        duplicate_key_rows = int(frame.duplicated(key_columns).sum())

        validation_rows.append({
            "check": f"{table_name} key",
            "rows_checked": len(frame),
            "issue_count": null_key_rows + duplicate_key_rows,
        })

        if null_key_rows or duplicate_key_rows:
            raise ValueError(
                f"{table_name} has null or duplicate key rows."
            )

    # Check that every item references existing dimension records.
    foreign_keys = [
        ("order_id", dim_orders, "order_id"),
        ("customer_id", dim_customers, "customer_id"),
        ("product_id", dim_products, "product_id"),
        ("seller_id", dim_sellers, "seller_id"),
    ]

    for fact_column, dimension, dimension_key in foreign_keys:
        unmatched = int(
            (~fact_order_items[fact_column].isin(dimension[dimension_key])).sum()
        )

        validation_rows.append({
            "check": f"fact_order_items -> {fact_column}",
            "rows_checked": len(fact_order_items),
            "issue_count": unmatched,
        })

        if unmatched:
            raise ValueError(
                f"{unmatched} item rows have no matching {fact_column}."
            )

    for table_name, (frame, _) in tables.items():
        frame.to_csv(
            PROCESSED_DIR / f"{table_name}.csv",
            index=False,
            float_format="%.2f",
            encoding="utf-8",
        )

    validation = pd.DataFrame(validation_rows)
    validation.to_csv(
        REPORTS_DIR / "preparation_validation.csv",
        index=False,
        encoding="utf-8",
    )

    print("=== Prepared tables ===")
    for table_name, (frame, _) in tables.items():
        print(f"{table_name}: {len(frame):,} rows")

    print("\n=== Validation checks: zero issues means passed ===")
    print(validation.to_string(index=False))

    print(f"\nProcessed files saved in: {PROCESSED_DIR}")


if __name__ == "__main__":
    main()
