from pathlib import Path

import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = PROJECT_DIR / "reports" / "delivered_payment_reconciliation.csv"
OUTPUT_FILE = PROJECT_DIR / "reports" / "largest_payment_differences.csv"

df = pd.read_csv(INPUT_FILE)

df["item_value_plus_freight"] = (
    df["item_price_value"] + df["recorded_freight"]
)

for column in ["item_price_value", "recorded_freight", "payment_total"]:
    df[column] = pd.to_numeric(df[column], errors="raise")

# Recreate the combined amount from the columns saved by the previous script.
df["item_value_plus_freight"] = (
    df["item_price_value"] + df["recorded_freight"]
)
df["payment_difference"] = (
    df["payment_total"] - df["item_value_plus_freight"]
)
df["absolute_difference"] = df["payment_difference"].abs()

tolerance = 0.01
mismatches = df.loc[df["absolute_difference"] > tolerance].copy()

print(f"Orders compared: {len(df):,}")
print(f"Orders differing by more than {tolerance:.2f}: {len(mismatches):,}")
print(
    "Payment higher by more than tolerance: "
    f"{int((df['payment_difference'] > tolerance).sum()):,}"
)
print(
    "Item price + freight higher by more than tolerance: "
    f"{int((df['payment_difference'] < -tolerance).sum()):,}"
)
print(f"Net difference across compared orders: {df['payment_difference'].sum():,.2f}")
print(f"Largest absolute difference: {df['absolute_difference'].max():,.2f}")

largest = mismatches.nlargest(10, "absolute_difference")

print("\n=== Ten largest order-level differences ===")
print(
    largest[
        [
            "order_id",
            "item_value_plus_freight",
            "payment_total",
            "payment_difference",
        ]
    ].to_string(index=False)
)

largest.to_csv(OUTPUT_FILE, index=False)
print(f"\nSaved: {OUTPUT_FILE}")
