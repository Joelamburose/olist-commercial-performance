USE olist_commercial_analysis;

WITH item_totals AS (
    SELECT
        order_id,
        SUM(item_price) AS item_sales_value_proxy,
        SUM(recorded_freight) AS recorded_freight
    FROM fact_order_items
    GROUP BY order_id
),
orders_by_month AS (
    SELECT
        DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS purchase_month,
        o.order_id,
        o.order_status,
        i.order_id AS order_with_items,
        i.item_sales_value_proxy,
        i.recorded_freight
    FROM dim_orders AS o
    LEFT JOIN item_totals AS i
        ON i.order_id = o.order_id
    WHERE o.order_purchase_timestamp IS NOT NULL
)
SELECT
    purchase_month,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN order_with_items IS NOT NULL THEN 1 ELSE 0 END)
        AS orders_with_item_records,
    SUM(CASE WHEN order_status = 'delivered' THEN 1 ELSE 0 END)
        AS delivered_orders,
    SUM(CASE WHEN order_status = 'canceled' THEN 1 ELSE 0 END)
        AS canceled_orders,
    ROUND(
        100.0 * SUM(CASE WHEN order_status = 'canceled' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0),
        2
    ) AS cancellation_rate_pct,
    ROUND(
        SUM(CASE
            WHEN order_status = 'delivered'
            THEN COALESCE(item_sales_value_proxy, 0)
            ELSE 0
        END),
        2
    ) AS delivered_item_sales_value_proxy,
    ROUND(
        SUM(CASE
            WHEN order_status = 'canceled'
            THEN COALESCE(item_sales_value_proxy, 0)
            ELSE 0
        END),
        2
    ) AS canceled_item_value_exposure,
    ROUND(
        SUM(CASE
            WHEN order_status = 'delivered'
            THEN COALESCE(recorded_freight, 0)
            ELSE 0
        END),
        2
    ) AS delivered_recorded_freight
FROM orders_by_month
GROUP BY purchase_month
ORDER BY purchase_month;

