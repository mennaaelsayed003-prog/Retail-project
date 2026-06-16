-- ============================================================
-- Fix: Remove fragmented old data (2014-2017) so charts show
-- a clean contiguous range 2021-2024 after re-running the ETL.
-- Step 1: Delete records with original (unshifted) dates
-- ============================================================

-- 1. Remove fact_sales records pointing to old years
DELETE FROM warehouse.fact_sales
WHERE date_key IN (
    SELECT date_key FROM warehouse.dim_date
    WHERE year IN (2014, 2015, 2016, 2017)
);

-- 2. Remove fact_fulfillment records pointing to old years
DELETE FROM warehouse.fact_fulfillment
WHERE order_date_key IN (
    SELECT date_key FROM warehouse.dim_date
    WHERE year IN (2014, 2015, 2016, 2017)
);

-- 3. Remove fact_inventory_snapshot records pointing to old years
DELETE FROM warehouse.fact_inventory_snapshot
WHERE date_key IN (
    SELECT date_key FROM warehouse.dim_date
    WHERE year IN (2014, 2015, 2016, 2017)
);

-- 4. Remove fact_warehouse_events records pointing to old years
DELETE FROM warehouse.fact_warehouse_events
WHERE date_key IN (
    SELECT date_key FROM warehouse.dim_date
    WHERE year IN (2014, 2015, 2016, 2017)
);

-- 5. Remove old dim_date entries (years before 2021)
DELETE FROM warehouse.dim_date
WHERE year < 2021;

-- 6. Remove future dim_date entries (beyond data range)
DELETE FROM warehouse.dim_date
WHERE year > 2024;

-- 7. Verify: only 2024 data should remain
SELECT d.year, COUNT(*) as rows
FROM warehouse.fact_sales fs
JOIN warehouse.dim_date d ON fs.date_key = d.date_key
GROUP BY d.year
ORDER BY d.year;
