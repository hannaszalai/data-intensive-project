
-- =====================================================
-- FoodGo - Project 2
-- File: 06_seed_data.sql
-- Description: Generate mock data for PostgreSQL
--
-- Creates:
--   120 demo customers
--   10 demo drivers
--   5 demo restaurant owners
--   2 demo admins
--   300 regional orders
--   600 order items
--   300 mock payments
--
-- Regions:
--   FI-LPR: Lappeenranta
--   FI-HEL: Helsinki
--
-- Prerequisites:
--   users, customers, drivers, orders, order_items,
--   payments and regional partitions must exist.
--
-- Note:
--   Restaurant IDs (REST-101, REST-201) and menu item IDs
--   (ITEM-1001/1002, ITEM-2001/2002) are synchronized with MongoDB.
-- =====================================================

BEGIN;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- =====================================================
-- 1. GENERATE CUSTOMERS
-- =====================================================

WITH hashed AS (
    SELECT crypt('DEMO_ONLY_NOT_A_PASSWORD_HASH', gen_salt('bf')) AS pwd
)
INSERT INTO users (
    username,
    email,
    phone_number,
    password_hash,
    role
)
SELECT
    'demo_customer_' || n,
    'customer' || n || '@foodgo.test',
    '+358400' || LPAD(n::TEXT, 6, '0'),
    hashed.pwd,
    'CUSTOMER'
FROM generate_series(1, 120) AS n, hashed
ON CONFLICT (username) DO UPDATE
SET password_hash = EXCLUDED.password_hash;


INSERT INTO customers (
    customer_id,
    default_address
)
SELECT
    u.user_id,
    CASE
        WHEN split_part(u.username, '_', 3)::INT % 2 = 0
        THEN 'Helsinki, Finland'
        ELSE 'Lappeenranta, Finland'
    END
FROM users u
WHERE u.username ~ '^demo_customer_[0-9]+$'
  AND split_part(u.username, '_', 3)::INT
      BETWEEN 1 AND 120
ON CONFLICT (customer_id) DO NOTHING;

-- ===================================================== 
-- 1B. GENERATE DRIVERS                                  
-- ===================================================== 

WITH hashed AS (
    SELECT crypt('DEMO_ONLY_NOT_A_PASSWORD_HASH', gen_salt('bf')) AS pwd
)
INSERT INTO users (
    username,
    email,
    phone_number,
    password_hash,
    role
)
SELECT
    'demo_driver_' || n,
    'driver' || n || '@foodgo.test',
    '+358450' || LPAD(n::TEXT, 6, '0'),
    hashed.pwd,
    'DRIVER'
FROM generate_series(1, 10) AS n, hashed
ON CONFLICT (username) DO UPDATE
SET password_hash = EXCLUDED.password_hash;                       


INSERT INTO drivers (                                    
    driver_id,                                           
    transport_type,                                      
    is_available                                         
)                                                        
SELECT                                                   
    u.user_id,                                           
    CASE                                                 
        WHEN split_part(u.username, '_', 3)::INT % 3 = 0 
        THEN 'BICYCLE'                                   
        WHEN split_part(u.username, '_', 3)::INT % 3 = 1 
        THEN 'CAR'                                       
        ELSE 'SCOOTER'                                   
    END,                                                 
    TRUE                                                 
FROM users u                                             
WHERE u.username ~ '^demo_driver_[0-9]+$'                
  AND split_part(u.username, '_', 3)::INT                
      BETWEEN 1 AND 10                                   
ON CONFLICT (driver_id) DO NOTHING; 

-- =====================================================
-- 1C. GENERATE RESTAURANT OWNERS
-- =====================================================

WITH hashed AS (
    SELECT crypt('DEMO_ONLY_NOT_A_PASSWORD_HASH', gen_salt('bf')) AS pwd
),
demo_restaurants(n, rest_id) AS (
    VALUES
        (1, 'REST-101'),
        (2, 'REST-201'),
        (3, 'REST-102'),
        (4, 'REST-202'),
        (5, 'REST-103')
)
INSERT INTO users (
    username,
    email,
    phone_number,
    password_hash,
    role
)
SELECT
    dr.rest_id,
    'restaurant' || dr.n || '@foodgo.test',
    '+358460' || LPAD(dr.n::TEXT, 6, '0'),
    hashed.pwd,
    'RESTAURANT'
FROM demo_restaurants dr, hashed
ON CONFLICT (username) DO UPDATE
SET password_hash = EXCLUDED.password_hash;

-- =====================================================
-- 1D. GENERATE ADMINS
-- =====================================================

WITH hashed AS (
    SELECT crypt('DEMO_ONLY_NOT_A_PASSWORD_HASH', gen_salt('bf')) AS pwd
)
INSERT INTO users (
    username,
    email,
    phone_number,
    password_hash,
    role
)
SELECT
    'demo_admin_' || n,
    'admin' || n || '@foodgo.test',
    '+358470' || LPAD(n::TEXT, 6, '0'),
    hashed.pwd,
    'ADMIN'
FROM generate_series(1, 2) AS n, hashed
ON CONFLICT (username) DO UPDATE
SET password_hash = EXCLUDED.password_hash;


-- =====================================================
-- 2. GENERATE REGIONAL ORDERS AND ORDER ITEMS
-- =====================================================

DO $$
DECLARE
    i INTEGER;
    v_customer_id BIGINT;
    v_driver_id BIGINT;
    v_order_id BIGINT;
    v_region VARCHAR(20);
    v_restaurant_id VARCHAR(64);
    v_address TEXT;
BEGIN

    -- Skip seeding if orders already exist
    IF EXISTS (SELECT 1 FROM orders LIMIT 1) THEN
        RETURN;
    END IF;

    FOR i IN 1..300 LOOP

        -- Choose the restaurant region and a real delivery address
        IF i % 2 = 0 THEN
            v_region := 'FI-HEL';
            v_restaurant_id := 'REST-201';
            v_address := CASE (i / 2) % 3
                WHEN 0 THEN 'Mannerheimintie 10, Helsinki'
                WHEN 1 THEN 'Aleksanterinkatu 52, Helsinki'
                ELSE 'Fredrikinkatu 33, Helsinki'
            END;
        ELSE
            v_region := 'FI-LPR';
            v_restaurant_id := 'REST-101';
            v_address := CASE (i / 2) % 4
                WHEN 0 THEN 'Skinnarilankatu 34, Lappeenranta'
                WHEN 1 THEN 'Valtakatu 20, Lappeenranta'
                WHEN 2 THEN 'Kauppakatu 15, Lappeenranta'
                ELSE 'Saimaankatu 11, Lappeenranta'
            END;
        END IF;

        

        -- Find an existing demo customer
        SELECT c.customer_id
        INTO STRICT v_customer_id
        FROM customers c
        JOIN users u
          ON u.user_id = c.customer_id
        WHERE u.username =
            'demo_customer_' ||
            (((i - 1) % 120) + 1);

        -- Assign a driver for ON_THE_WAY and DELIVERED orders
        IF i % 5 IN (0, 4) THEN
            SELECT d.driver_id
            INTO STRICT v_driver_id
            FROM drivers d
            JOIN users u
              ON u.user_id = d.driver_id
            WHERE u.username =
                'demo_driver_' ||
                (((i - 1) % 10) + 1);
        ELSE
            v_driver_id := NULL; 
        END IF;                                              

        -- Create the order
        INSERT INTO orders (
            customer_id,
            driver_id,
            restaurant_id,
            restaurant_region_id,
            status,
            total_amount,
            delivery_address
        )
        VALUES (
            v_customer_id,
            v_driver_id,
            v_restaurant_id,
            v_region,
            CASE
                WHEN i % 5 = 0 THEN 'DELIVERED'
                WHEN i % 5 = 1 THEN 'PENDING'
                WHEN i % 5 = 2 THEN 'ACCEPTED'
                WHEN i % 5 = 3 THEN 'PREPARING'
                ELSE 'ON_THE_WAY'
            END,
            25.50,
            v_address
        )
        RETURNING order_id INTO v_order_id;

                -- Create two items for the order
        INSERT INTO order_items (
            order_id,
            restaurant_region_id,
            line_no,
            menu_item_id,
            amount,
            unit_price
        )
        VALUES
        (
            v_order_id,
            v_region,
            1,
            CASE WHEN v_region = 'FI-HEL' THEN 'ITEM-2001' ELSE 'ITEM-1001' END,
            2,
            9.50
        ),
        (
            v_order_id,
            v_region,
            2,
            CASE WHEN v_region = 'FI-HEL' THEN 'ITEM-2002' ELSE 'ITEM-1002' END,
            1,
            6.50
        );

    END LOOP;

END $$;


-- =====================================================
-- 3. GENERATE PAYMENTS
-- =====================================================

INSERT INTO payments (
    order_id,
    restaurant_region_id,
    amount,
    payment_method,
    payment_status,
    transaction_reference
)
SELECT
    o.order_id,
    o.restaurant_region_id,
    o.total_amount,

    CASE
        WHEN o.order_id % 2 = 0
        THEN 'CARD'
        ELSE 'CASH'
    END,

    CASE
        WHEN o.status = 'DELIVERED'
        THEN 'COMPLETED'
        ELSE 'PENDING'
    END,

    'MOCK-' ||
    o.restaurant_region_id ||
    '-' || o.order_id

FROM orders o

ON CONFLICT (
    order_id,
    restaurant_region_id
)
DO NOTHING;

COMMIT;


-- =====================================================
-- 4. VERIFY GENERATED DATA
-- =====================================================

SELECT 'Customers' AS entity, COUNT(*) AS total
FROM customers

UNION ALL

SELECT 'Drivers', COUNT(*)
FROM drivers

UNION ALL

SELECT 'Orders', COUNT(*)
FROM orders

UNION ALL

SELECT 'OrderItems', COUNT(*)
FROM order_items

UNION ALL

SELECT 'Payments', COUNT(*)
FROM payments;


-- =====================================================
-- 5. VERIFY REGIONAL PARTITIONING
-- =====================================================

SELECT
    restaurant_region_id,
    tableoid::regclass AS physical_partition,
    COUNT(*) AS total_orders
FROM orders
GROUP BY restaurant_region_id, tableoid
ORDER BY restaurant_region_id;


-- =====================================================
-- 6. VERIFY ORDER TOTALS
-- =====================================================

SELECT
    o.order_id,
    o.restaurant_region_id,
    o.total_amount,
    SUM(oi.amount * oi.unit_price) AS calculated_total
FROM orders o

JOIN order_items oi
    ON oi.order_id = o.order_id
   AND oi.restaurant_region_id =
       o.restaurant_region_id


GROUP BY
    o.order_id,
    o.restaurant_region_id,
    o.total_amount

HAVING o.total_amount <>
       SUM(oi.amount * oi.unit_price);
