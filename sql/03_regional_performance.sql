-- Regional performance by customer state.
-- Cancellation counts and rates include only orders with item records.
USE olist_commercial_analysis;

WITH order_level AS (
    SELECT
        order_id,
        customer_id,
        SUM(item_price) AS item_value_proxy,
        SUM(recorded_freight) AS freight_value
    FROM fact_order_items
    GROUP BY order_id, customer_id
),
regional_orders AS (
    SELECT
        c.customer_state,
        o.order_id,
        o.order_status,
        ol.item_value_proxy,
        ol.freight_value
    FROM order_level AS ol
    JOIN dim_orders AS o
        ON o.order_id = ol.order_id
    JOIN dim_customers AS c
        ON c.customer_id = ol.customer_id
)
SELECT
    customer_state,
    COUNT(DISTINCT order_id) AS orders_with_item_records,
    COUNT(DISTINCT CASE
        WHEN order_status = 'delivered' THEN order_id
    END) AS delivered_orders,
    COUNT(DISTINCT CASE
        WHEN order_status = 'canceled' THEN order_id
    END) AS canceled_orders,
    ROUND(
        100.0 * COUNT(DISTINCT CASE
            WHEN order_status = 'canceled' THEN order_id
        END) / NULLIF(COUNT(DISTINCT order_id), 0),
        2
    ) AS cancellation_rate_pct,
    ROUND(SUM(CASE
        WHEN order_status = 'delivered' THEN item_value_proxy
        ELSE 0
    END), 2) AS delivered_item_sales_value_proxy,
    ROUND(SUM(CASE
        WHEN order_status = 'delivered' THEN freight_value
        ELSE 0
    END), 2) AS delivered_recorded_freight,
    ROUND(
        100.0 * SUM(CASE
            WHEN order_status = 'delivered' THEN freight_value
            ELSE 0
        END) / NULLIF(SUM(CASE
            WHEN order_status = 'delivered' THEN item_value_proxy
            ELSE 0
        END), 0),
        2
    ) AS freight_pct_of_delivered_item_value
FROM regional_orders
GROUP BY customer_state
ORDER BY delivered_item_sales_value_proxy DESC;
