-- =====================================================
-- FoodGo - Project 2
-- File: 03_order_items.sql
-- Description: Regional list-partitioned order_items table
-- =====================================================

CREATE TABLE IF NOT EXISTS order_items (
    order_id BIGINT NOT NULL,
    restaurant_region_id VARCHAR(20) NOT NULL,
    line_no INTEGER NOT NULL,
    menu_item_id VARCHAR(64) NOT NULL,
    amount INTEGER NOT NULL,
    unit_price NUMERIC(10,2) NOT NULL,

    PRIMARY KEY (order_id, restaurant_region_id, line_no),

    CONSTRAINT fk_order_items_orders
        FOREIGN KEY (order_id, restaurant_region_id)
        REFERENCES orders(order_id, restaurant_region_id),

    CONSTRAINT chk_order_items_amount
        CHECK (amount > 0),

    CONSTRAINT chk_order_items_unit_price
        CHECK (unit_price >= 0)
) PARTITION BY LIST (restaurant_region_id);

CREATE TABLE IF NOT EXISTS order_items_fi_lpr
    PARTITION OF order_items
    FOR VALUES IN ('FI-LPR');

CREATE TABLE IF NOT EXISTS order_items_fi_hel
    PARTITION OF order_items
    FOR VALUES IN ('FI-HEL');

CREATE TABLE IF NOT EXISTS order_items_fi_lah
    PARTITION OF order_items
    FOR VALUES IN ('FI-LAH');

CREATE TABLE IF NOT EXISTS order_items_default
    PARTITION OF order_items
    DEFAULT;
