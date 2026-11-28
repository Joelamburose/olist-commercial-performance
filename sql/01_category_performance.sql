USE olist_commercial_analysis;

WITH category_summary AS (
    SELECT
        p.category_for_reporting,
        COUNT(DISTINCT f.order_id) AS delivered_orders,
        COUNT(*) AS item_lines,
        COUNT(DISTINCT f.product_id) AS distinct_products,
        SUM(f.item_price) AS item_sales_value_proxy,
        SUM(f.recorded_freight) AS recorded_freight
    FROM fact_order_items AS f
    JOIN dim_orders AS o
        ON o.order_id = f.order_id
    JOIN dim_products AS p
        ON p.product_id = f.product_id
    WHERE o.order_status = 'delivered'
    GROUP BY p.category_for_reporting
)
SELECT
    category_for_reporting,
    delivered_orders,
    item_lines,
    distinct_products,
    ROUND(item_sales_value_proxy, 2)
        AS delivered_item_sales_value_proxy,
    ROUND(
        100.0 * item_sales_value_proxy
        / NULLIF(SUM(item_sales_value_proxy) OVER (), 0),
        2
    ) AS pct_of_delivered_item_value,
    ROUND(recorded_freight, 2) AS recorded_freight,
    ROUND(
        100.0 * recorded_freight
        / NULLIF(item_sales_value_proxy, 0),
        2
    ) AS recorded_freight_pct_of_item_value
FROM category_summary
ORDER BY item_sales_value_proxy DESC;


USE olist_commercial_analysis;

WITH canceled_order_coverage AS (
    SELECT
        COUNT(DISTINCT o.order_id) AS total_canceled_orders,
        COUNT(DISTINCT CASE
            WHEN f.order_id IS NOT NULL THEN o.order_id
        END) AS canceled_orders_with_items
    FROM dim_orders AS o
    LEFT JOIN fact_order_items AS f
        ON o.order_id = f.order_id
    WHERE o.order_status = 'canceled'
),
category_summary AS (
    SELECT
        p.category_for_reporting,
        COUNT(DISTINCT o.order_id) AS canceled_orders_in_category,
        COUNT(*) AS item_lines,
        SUM(f.item_price) AS recorded_item_price_value,
        SUM(f.recorded_freight) AS recorded_freight
    FROM dim_orders AS o
    JOIN fact_order_items AS f
        ON o.order_id = f.order_id
    JOIN dim_products AS p
        ON f.product_id = p.product_id
    WHERE o.order_status = 'canceled'
    GROUP BY p.category_for_reporting
)
SELECT
    c.category_for_reporting,
    coverage.total_canceled_orders,
    coverage.canceled_orders_with_items,
    coverage.total_canceled_orders
        - coverage.canceled_orders_with_items
        AS canceled_orders_without_items,
    c.canceled_orders_in_category,
    c.item_lines,
    ROUND(c.recorded_item_price_value, 2)
        AS recorded_item_price_value,
    ROUND(
        100.0 * c.recorded_item_price_value
        / NULLIF(SUM(c.recorded_item_price_value) OVER (), 0),
        2
    ) AS pct_of_canceled_item_value,
    ROUND(c.recorded_freight, 2) AS recorded_freight
FROM category_summary AS c
CROSS JOIN canceled_order_coverage AS coverage
ORDER BY c.recorded_item_price_value DESC;


USE olist_commercial_analysis;

WITH order_category AS (
    SELECT DISTINCT
        f.order_id,
        p.category_for_reporting
    FROM fact_order_items AS f
    JOIN dim_products AS p
        ON p.product_id = f.product_id
),
category_order_counts AS (
    SELECT
        oc.category_for_reporting,
        COUNT(*) AS orders_with_category,
        SUM(
            CASE WHEN o.order_status = 'canceled' THEN 1 ELSE 0 END
        ) AS canceled_orders_with_category,
        SUM(
            CASE WHEN o.order_status = 'delivered' THEN 1 ELSE 0 END
        ) AS delivered_orders_with_category
    FROM order_category AS oc
    JOIN dim_orders AS o
        ON o.order_id = oc.order_id
    GROUP BY oc.category_for_reporting
),
canceled_item_values AS (
    SELECT
        p.category_for_reporting,
        COUNT(*) AS canceled_item_lines,
        SUM(f.item_price) AS canceled_item_price_value,
        SUM(f.recorded_freight) AS canceled_recorded_freight
    FROM fact_order_items AS f
    JOIN dim_orders AS o
        ON o.order_id = f.order_id
    JOIN dim_products AS p
        ON p.product_id = f.product_id
    WHERE o.order_status = 'canceled'
    GROUP BY p.category_for_reporting
)
SELECT
    c.category_for_reporting,
    c.orders_with_category,
    c.canceled_orders_with_category,
    ROUND(
        100.0 * c.canceled_orders_with_category
        / NULLIF(c.orders_with_category, 0),
        2
    ) AS cancellation_rate_pct,
    c.delivered_orders_with_category,
    COALESCE(v.canceled_item_lines, 0) AS canceled_item_lines,
    ROUND(COALESCE(v.canceled_item_price_value, 0), 2)
        AS canceled_item_price_value,
    ROUND(COALESCE(v.canceled_recorded_freight, 0), 2)
        AS canceled_recorded_freight
FROM category_order_counts AS c
LEFT JOIN canceled_item_values AS v
    ON v.category_for_reporting = c.category_for_reporting
ORDER BY
    c.canceled_orders_with_category DESC,
    cancellation_rate_pct DESC;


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
