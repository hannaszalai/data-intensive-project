-- =====================================================
-- FoodGo - Project 2
-- File: 04_test_partitioning.sql
-- Description: Verify PostgreSQL regional partition pruning
-- =====================================================

-- 1. Check row distribution across physical partitions
SELECT
    restaurant_region_id,
    tableoid::regclass AS physical_partition,
    COUNT(*) AS order_count
FROM orders
GROUP BY restaurant_region_id, tableoid
ORDER BY restaurant_region_id;

-- 2. Verify partition pruning plan for FI-LPR queries
EXPLAIN (COSTS OFF)
SELECT order_id, customer_id, restaurant_id, status
FROM orders
WHERE restaurant_region_id = 'FI-LPR'
  AND status = 'PREPARING';
