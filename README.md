# Olist Commercial Performance Analysis

A data analytics portfolio project exploring delivered item-value proxy, product-category performance, customer-state patterns, cancellations, and recorded freight signals in Olist's Brazilian e-commerce dataset.

## Business question

> Which product categories and customer regions drive delivered sales-value proxy, and where do cancellations or high recorded freight values identify areas leadership should investigate?

## Executive summary

- The dataset contains **99,441 orders**, including **96,478 delivered** and **625 canceled** orders. The overall cancellation rate is **0.63%**.
  
- Delivered item-value proxy totals **R$13,221,498.11**.
  
- Recorded freight on delivered items totals **R$2,198,275.64**. That's **16.63%** of delivered item value; it is an investigation signal, not a margin measure.
- **São Paulo (SP)** contributes **R$5,067,633.16**, approximately **38.3%** of delivered item value.
  
- **Health & beauty** is the largest category by delivered item value, at **R$1,233,131.72** or **9.33%** of the total. The top five categories together   contribute **39.8%**.
  
- The displayed Jan–Dec 2017 cancellation trend peaks at **1.23% in March 2017**.

## Dashboard

The Power BI report includes three pages in the main navigation:

1. **Overview** — headline measures, category and state comparisons, and investigation signals.

2. **Category Performance** — category value, freight intensity, and item-linked cancellation comparisons.

3. **Regions & Trends** — monthly order and cancellation trends, plus customer-state detail.

A hidden **Category Details** page is available through drill-through from a category in Category Performance. It shows category-specific measures, a monthly trend, and a customer-state breakdown. The main pages have synced purchase-month, product-category, and customer-state slicers, with a Reset filters button. Monthly report visuals focus on Jan–Dec 2017.

## Report screenshots

### Overview
![Overview report page](reports/screenshots/overview.png)

### Category Performance
![Category Performance report page](reports/screenshots/category_performance.png)

### Regions & Trends
![Regions & Trends report page](reports/screenshots/regions_trends.png)

### Category Details — Health & beauty
![Category Details drill-through page](reports/screenshots/category_details_health_beauty.png)

## Key category results

| Category | Delivered item-value proxy | Share of delivered value | Recorded freight / item value |
|---|---:|---:|---:|
| Health & beauty | R$1,233,131.72 | 9.33% | 14.51% |
| Watches & gifts | R$1,166,176.98 | 8.82% | 8.42% |
| Bed bath table | R$1,023,434.76 | 7.74% | 19.72% |
| Sports & leisure | R$954,852.55 | 7.22% | 17.11% |
| Computers & accessories | R$888,724.61 | 6.72% | 16.20% |

## Key customer-state results

| Customer state | Delivered item-value proxy |
|---|---:|
| SP | R$5,067,633.16 |
| RJ | R$1,759,651.13 |
| MG | R$1,552,481.83 |
| RS | R$728,897.47 |
| PR | R$666,063.51 |

## Areas to investigate

- **Geographic concentration.** São Paulo contributes about **38.3%** of delivered item-value proxy. Track its share over time and assess targeted growth opportunities in other states to diversify regional contribution. São Paulo is Brazil's most populous state; this analysis does not benchmark value against population, so the concentration alone does not establish over-reliance.

- **Freight intensity.** Recorded freight-to-item-value ratios exceed the **16.63%** overall benchmark in Office furniture (**25.01%**), Furniture décor (**23.65%**), and Housewares (**23.19%**). Validate actual carrier charges, routes, item mix, and other operating details before taking action.

- **Cancellation coverage gap.** **164 of 625 canceled orders** have no item records. They cannot be assigned to a product category or included in item-linked category/state cancellation comparisons.

- **Monthly display guardrail.** The monthly cancellation chart covers Jan–Dec 2017 and suppresses rate values for months with fewer than 100 orders. This is a display choice, not a universal statistical threshold.

## Data model and metric definitions

The Power BI model uses `fact_orders`, imported through Power Query from Olist's `olist_orders_dataset.csv`, and `dim_date`, a DAX calculated table built with `CALENDAR` across the minimum and maximum nonblank `fact_orders[Purchase Date]`. The date table includes date, year, month number, month, year-month, and year-month sort columns. Relationships use single-direction filtering: `dim_customers` and `dim_date` filter `fact_orders`; `fact_orders` filters `fact_order_items`; and `dim_products` filters `fact_order_items`. The MySQL schema in `sql/00_schema.sql` defines `dim_orders`, `dim_customers`, `dim_products`, `dim_sellers`, and `fact_order_items`; it does not create the Power BI `fact_orders` or `dim_date` tables.

- **Delivered item-value proxy:** Sum of item prices for delivered orders. It is not verified recognized revenue.

- **Recorded freight:** Sum of recorded freight values for delivered item lines. It is not confirmed actual carrier expense.

- **Freight-to-item-value ratio:** Delivered recorded freight divided by delivered item value. It is not profit or margin.

- **All-order cancellation rate:** Canceled orders divided by all orders, including canceled orders without item records.

- **Category cancellation rate:** Distinct canceled orders with recorded item lines divided by distinct item-linked orders in the selected category. Orders can contain multiple categories, so category order counts can overlap.

- **Delivered category orders:** Distinct delivered orders containing the selected category; the same order may be counted in more than one category.

The order-level cancellation measure and the item-linked category cancellation measure answer different questions and use different denominators.

## Validation and interpretation

Payment totals were used as a validation cross-check, not as the definition of delivered item value. One delivered order lacked a payment total; among the compared delivered orders, 383 differed from item-plus-freight totals by more than R$0.01. The aggregate payment and item-plus-freight totals were close, but the differences were not fully explained. For this reason, item price is described as a **proxy**, not verified revenue.

Findings are descriptive. The dataset does not provide the complete cost, margin, or operational context needed to prove why cancellations or high recorded freight ratios occur.

## Tools and repository contents

- **Python and pandas** — data auditing, profiling, table preparation, and validation.

- **MySQL 8.0** — database schema and analytical queries.

- **Power BI Desktop and DAX** — data model, measures, and interactive report.

Public repository files:
- `requirements.txt` — lists `pandas`, the dependency used by the published Python scripts.
- `sql/` — schema and category, monthly, and regional analysis queries; see [SQL analysis](#sql-analysis).
- `src/` — selected Python scripts:
  - `01_audit_raw.py` — audits raw data files.
  - `05_profile_commercial_data.py` — profiles commercial data.
  - `06_reconcile_payments.py` and `07_diagnose_payment_differences.py` — cross-check payment totals and examine differences.
  - `09_audit_dimension_joins.py` — checks dimension-join coverage.
  - `10_prepare_analysis_tables.py` — prepares analysis tables.
  - `17_reconcile_state_values.py` — reconciles state-level values.
- `reports/screenshots/` — dashboard screenshots.

### Reproducibility

After downloading the Kaggle CSVs into `data/raw/olist/`, the published scripts `01_audit_raw.py`, `05_profile_commercial_data.py`, `06_reconcile_payments.py`, `07_diagnose_payment_differences.py`, `09_audit_dimension_joins.py`, `10_prepare_analysis_tables.py`, and `17_reconcile_state_values.py` can be run with pandas alone. Run `06_reconcile_payments.py` before `07_diagnose_payment_differences.py`.

These are selected scripts, not a complete end-to-end workflow. The original CSV files, MySQL loading scripts `11–16`, and Power BI Desktop file are not included. The SQL queries require a populated database, so database loading and refreshing the Power BI report cannot be reproduced from this repository alone. Dashboard screenshots are provided for review.

## SQL analysis

Analysis queries use the `olist_commercial_analysis` MySQL database.

| File | What it covers | Techniques |
|---|---|---|
| `sql/00_schema.sql` | Creates the database and five MySQL tables | Primary keys, foreign keys, indexes |
| `sql/01_category_performance.sql` | Category value, share of total, freight intensity, and cancellations | CTEs, joins, conditional aggregation, `SUM() OVER()` for share of total |
| `sql/02_monthly_performance.sql` | Monthly orders, cancellations, delivered item-value proxy, and recorded freight | CTEs, `LEFT JOIN`, conditional aggregation |
| `sql/03_regional_performance.sql` | Customer-state results, including cancellation rates among orders with item records | CTEs, joins, conditional aggregation, `COUNT(DISTINCT CASE...)` |

## Dataset attribution and responsible sharing

Source: [Brazilian E-Commerce Public Dataset by Olist on Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).

The raw CSV files are not included in this repository. Download them from Kaggle (link above) and follow the dataset's terms of use.

## Author

**Joel Amburose** · [LinkedIn](https://www.linkedin.com/in/joel-amburose-36124a424) · [Email](mailto:joelamburose@gmail.com)
