from pathlib import Path

import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_DIR / "data" / "raw" / "olist"
REPORTS_DIR = PROJECT_DIR / "reports"

# Skip this large file for the initial audit; state-level analysis
# does not require detailed geolocation data.
SKIP_FILES = {"olist_geolocation_dataset.csv"}

# Candidate keys to check—not assumptions that they are unique.
CANDIDATE_KEYS = {
    "olist_orders_dataset.csv": ["order_id"],
    "olist_customers_dataset.csv": ["customer_id"],
    "olist_order_items_dataset.csv": ["order_id", "order_item_id"],
    "olist_order_payments_dataset.csv": ["order_id", "payment_sequential"],
    "olist_order_reviews_dataset.csv": ["review_id"],
    "olist_products_dataset.csv": ["product_id"],
    "olist_sellers_dataset.csv": ["seller_id"],
    "product_category_name_translation.csv": ["product_category_name"],
}


def main():
    if not RAW_DIR.exists():
        raise SystemExit(f"Raw-data folder not found: {RAW_DIR}")

    all_files = sorted(RAW_DIR.glob("*.csv"))
    if not all_files:
        raise SystemExit(f"No CSV files found in: {RAW_DIR}")

    files_to_check = [
        path for path in all_files if path.name not in SKIP_FILES
    ]

    inventory_rows = []
    key_check_rows = []

    print(f"CSV files found: {len(all_files)}")
    print(f"Files included in this audit: {len(files_to_check)}")
    print(f"Raw-data folder: {RAW_DIR}")

    for path in files_to_check:
        df = pd.read_csv(path, low_memory=False)
        null_counts = df.isna().sum()
        total_cells = df.shape[0] * df.shape[1]
        null_cells = int(null_counts.sum())

        inventory_rows.append({
            "file": path.name,
            "rows": len(df),
            "columns": len(df.columns),
            "raw_file_mb": round(path.stat().st_size / (1024 ** 2), 2),
            "full_duplicate_rows": int(df.duplicated().sum()),
            "null_cells": null_cells,
            "null_pct_of_cells": round(
                100 * null_cells / total_cells, 3
            ) if total_cells else 0,
        })

        print(f"\n--- {path.name} ---")
        print(f"Rows: {len(df):,} | Columns: {len(df.columns)}")
        print("Columns:", ", ".join(df.columns))
        print(f"Fully duplicated rows: {int(df.duplicated().sum()):,}")

        missing = null_counts[null_counts > 0]
        if missing.empty:
            print("Missing values: none")
        else:
            print("Missing values by column:")
            print(missing.to_string())

        candidate_key = CANDIDATE_KEYS.get(path.name)
        if candidate_key:
            missing_key_columns = [
                column for column in candidate_key if column not in df.columns
            ]

            if missing_key_columns:
                key_check_rows.append({
                    "file": path.name,
                    "candidate_key": " + ".join(candidate_key),
                    "status": (
                        "Missing columns: " + ", ".join(missing_key_columns)
                    ),
                })
            else:
                duplicate_mask = df.duplicated(
                    subset=candidate_key,
                    keep=False,
                )

                key_check_rows.append({
                    "file": path.name,
                    "candidate_key": " + ".join(candidate_key),
                    "status": "checked",
                    "rows_with_null_key": int(
                        df[candidate_key].isna().any(axis=1).sum()
                    ),
                    "rows_in_duplicate_key_groups": int(
                        duplicate_mask.sum()
                    ),
                })

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    inventory = pd.DataFrame(inventory_rows)
    key_checks = pd.DataFrame(key_check_rows)

    inventory.to_csv(REPORTS_DIR / "raw_data_inventory.csv", index=False)
    key_checks.to_csv(REPORTS_DIR / "raw_key_checks.csv", index=False)

    print("\n=== Inventory summary ===")
    print(inventory.to_string(index=False))

    print("\n=== Candidate-key checks ===")
    print(key_checks.to_string(index=False))

    print(f"\nReports saved in: {REPORTS_DIR}")


if __name__ == "__main__":
    main()

