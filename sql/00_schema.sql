-- Creates the Olist analysis database and its five MySQL tables.
-- This file defines the schema; it does not load data.

CREATE DATABASE IF NOT EXISTS olist_commercial_analysis
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE olist_commercial_analysis;

CREATE TABLE IF NOT EXISTS dim_orders (
    order_id VARCHAR(32) NOT NULL,
    order_status VARCHAR(20) NOT NULL,
    order_purchase_timestamp DATETIME NULL,
    order_approved_at DATETIME NULL,
    order_delivered_carrier_date DATETIME NULL,
    order_delivered_customer_date DATETIME NULL,
    order_estimated_delivery_date DATETIME NULL,
    PRIMARY KEY (order_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS dim_customers (
    customer_id VARCHAR(32) NOT NULL,
    customer_unique_id VARCHAR(32) NOT NULL,
    customer_zip_code_prefix VARCHAR(5) NOT NULL,
    customer_city VARCHAR(100) NOT NULL,
    customer_state CHAR(2) NOT NULL,
    PRIMARY KEY (customer_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS dim_products (
    product_id VARCHAR(32) NOT NULL,
    product_category_name VARCHAR(100) NULL,
    product_category_name_english VARCHAR(100) NULL,
    category_for_reporting VARCHAR(100) NOT NULL,
    category_label_source VARCHAR(70) NOT NULL,
    PRIMARY KEY (product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS dim_sellers (
    seller_id VARCHAR(32) NOT NULL,
    seller_zip_code_prefix VARCHAR(5) NOT NULL,
    seller_city VARCHAR(100) NOT NULL,
    seller_state CHAR(2) NOT NULL,
    PRIMARY KEY (seller_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS fact_order_items (
    order_id VARCHAR(32) NOT NULL,
    order_item_id INT NOT NULL,
    customer_id VARCHAR(32) NOT NULL,
    product_id VARCHAR(32) NOT NULL,
    seller_id VARCHAR(32) NOT NULL,
    shipping_limit_date DATETIME NULL,
    item_price DECIMAL(10,2) NOT NULL,
    recorded_freight DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (order_id, order_item_id),
    KEY ix_fact_customer (customer_id),
    KEY ix_fact_product (product_id),
    KEY ix_fact_seller (seller_id),
    CONSTRAINT fk_fact_order
        FOREIGN KEY (order_id) REFERENCES dim_orders(order_id),
    CONSTRAINT fk_fact_customer
        FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id),
    CONSTRAINT fk_fact_product
        FOREIGN KEY (product_id) REFERENCES dim_products(product_id),
    CONSTRAINT fk_fact_seller
        FOREIGN KEY (seller_id) REFERENCES dim_sellers(seller_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
