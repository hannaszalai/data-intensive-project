-- =====================================================
-- FoodGo - Project 2
-- File: 02_orders_partitioning.sql
-- Description: Regional list-partitioned orders table
-- =====================================================

CREATE TABLE IF NOT EXISTS orders (
    order_id BIGINT GENERATED ALWAYS AS IDENTITY,
    customer_id BIGINT NOT NULL,
    drivers_id BIGINT NULL,
    restaurant_id VARCHAR(64) NOT NULL,
    restaurant_region_id VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    total_amount NUMERIC(12,2) NOT NULL,
    delivery_address TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (order_id, restaurant_region_id),

    CONSTRAINT fk_orders_customer
        FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id),
    
    CONSTRAINT fk_orders_driver
        FOREIGN KEY (driver_id)
        REFERENCES drivers(driver_id),

    CONSTRAINT chk_orders_total_amount
        CHECK (total_amount >= 0),

    CONSTRAINT chk_orders_status
        CHECK (status IN (
            'NEW',
            'PENDING',
            'ACCEPTED',
            'PREPARING',
            'READY',
            'ON_THE_WAY',
            'DELIVERED',
            'CANCELLED'
        ))
) PARTITION BY LIST (restaurant_region_id);

CREATE TABLE IF NOT EXISTS orders_fi_lpr
    PARTITION OF orders
    FOR VALUES IN ('FI-LPR');

CREATE TABLE IF NOT EXISTS orders_fi_hel
    PARTITION OF orders
    FOR VALUES IN ('FI-HEL');

CREATE TABLE IF NOT EXISTS orders_fi_lah
    PARTITION OF orders
    FOR VALUES IN ('FI-LAH');

CREATE TABLE IF NOT EXISTS orders_default
    PARTITION OF orders
    DEFAULT;
