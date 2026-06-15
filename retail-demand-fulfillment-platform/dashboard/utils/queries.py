# ─── Executive Overview ─────────────────────────────────────────────

EXEC_KPIS = """
SELECT
    COALESCE(SUM(fs.sales), 0) AS total_sales,
    COALESCE(SUM(fs.profit), 0) AS total_profit,
    COUNT(DISTINCT fs.order_id) AS total_orders,
    COALESCE(AVG(ff.delivery_days), 0) AS avg_delivery_days
FROM warehouse.fact_sales fs
LEFT JOIN warehouse.fact_fulfillment ff ON fs.order_id = ff.order_id
"""

EXEC_KPIS_PREV = """
WITH current AS (
    SELECT
        COALESCE(SUM(fs.sales), 0) AS sales,
        COALESCE(SUM(fs.profit), 0) AS profit,
        COUNT(DISTINCT fs.order_id) AS orders
    FROM warehouse.fact_sales fs
    JOIN warehouse.dim_date d ON fs.date_key = d.date_key
    WHERE d.full_date >= '{start}' AND d.full_date <= '{end}'
),
prev AS (
    SELECT
        COALESCE(SUM(fs.sales), 0) AS sales,
        COALESCE(SUM(fs.profit), 0) AS profit,
        COUNT(DISTINCT fs.order_id) AS orders
    FROM warehouse.fact_sales fs
    JOIN warehouse.dim_date d ON fs.date_key = d.date_key
    WHERE d.full_date >= '{prev_start}' AND d.full_date <= '{prev_end}'
)
SELECT
    c.sales, c.profit, c.orders,
    CASE WHEN p.sales > 0 THEN (c.sales - p.sales) / p.sales * 100 ELSE 0 END AS sales_delta,
    CASE WHEN p.profit > 0 THEN (c.profit - p.profit) / p.profit * 100 ELSE 0 END AS profit_delta,
    CASE WHEN p.orders > 0 THEN (c.orders - p.orders) / p.orders * 100 ELSE 0 END AS orders_delta
FROM current c, prev p
"""

SALES_PROFIT_TREND = """
SELECT
    d.year,
    d.month,
    d.full_date,
    SUM(fs.sales) AS sales,
    SUM(fs.profit) AS profit
FROM warehouse.fact_sales fs
JOIN warehouse.dim_date d ON fs.date_key = d.date_key
GROUP BY d.year, d.month, d.full_date
ORDER BY d.full_date
"""

SALES_BY_CATEGORY = """
SELECT
    dp.category,
    SUM(fs.sales) AS sales,
    SUM(fs.profit) AS profit
FROM warehouse.fact_sales fs
JOIN warehouse.dim_product dp ON fs.product_key = dp.product_key
GROUP BY dp.category
ORDER BY sales DESC
"""

TOP_PRODUCTS = """
SELECT
    dp.product_name,
    SUM(fs.sales) AS sales,
    SUM(fs.quantity) AS quantity
FROM warehouse.fact_sales fs
JOIN warehouse.dim_product dp ON fs.product_key = dp.product_key
GROUP BY dp.product_name
ORDER BY sales DESC
LIMIT 10
"""

SALES_BY_REGION = """
SELECT
    dl.region,
    SUM(fs.sales) AS sales,
    SUM(fs.profit) AS profit
FROM warehouse.fact_sales fs
JOIN warehouse.dim_location dl ON fs.location_key = dl.location_key
GROUP BY dl.region
ORDER BY sales DESC
"""

SALES_BY_SEGMENT = """
SELECT
    dc.segment,
    SUM(fs.sales) AS sales,
    COUNT(DISTINCT fs.order_id) AS orders
FROM warehouse.fact_sales fs
JOIN warehouse.dim_customer dc ON fs.customer_key = dc.customer_key
GROUP BY dc.segment
ORDER BY sales DESC
"""

# ─── Sales Analytics ────────────────────────────────────────────────

SALES_FILTERED = """
SELECT
    d.year, d.month, d.full_date,
    SUM(fs.sales) AS sales, SUM(fs.profit) AS profit,
    SUM(fs.quantity) AS quantity, COUNT(DISTINCT fs.order_id) AS orders,
    SUM(fs.sales) / NULLIF(COUNT(DISTINCT fs.order_id), 0) AS avg_order_value
FROM warehouse.fact_sales fs
JOIN warehouse.dim_date d ON fs.date_key = d.date_key
JOIN warehouse.dim_product dp ON fs.product_key = dp.product_key
JOIN warehouse.dim_location dl ON fs.location_key = dl.location_key
JOIN warehouse.dim_customer dc ON fs.customer_key = dc.customer_key
JOIN warehouse.dim_ship_mode dsm ON fs.ship_mode_key = dsm.ship_mode_key
WHERE 1=1 {filters}
GROUP BY d.year, d.month, d.full_date
ORDER BY d.full_date
"""

SALES_SUMMARY = """
SELECT
    COALESCE(SUM(fs.sales), 0) AS total_sales,
    COALESCE(SUM(fs.profit), 0) AS total_profit,
    COUNT(DISTINCT fs.order_id) AS total_orders,
    COALESCE(SUM(fs.quantity), 0) AS total_quantity,
    COALESCE(AVG(fs.discount), 0) AS avg_discount
FROM warehouse.fact_sales fs
JOIN warehouse.dim_date d ON fs.date_key = d.date_key
JOIN warehouse.dim_product dp ON fs.product_key = dp.product_key
JOIN warehouse.dim_location dl ON fs.location_key = dl.location_key
JOIN warehouse.dim_customer dc ON fs.customer_key = dc.customer_key
WHERE 1=1 {filters}
"""

# ─── Inventory ──────────────────────────────────────────────────────

INVENTORY_OVERVIEW = """
SELECT
    COALESCE(SUM(fi.stock_quantity), 0) AS total_stock,
    COUNT(CASE WHEN fi.stock_quantity < fi.reorder_point THEN 1 END) AS low_stock_count,
    COALESCE(AVG(fi.stock_quantity::decimal / NULLIF(fi.reorder_point, 0)), 0) AS avg_stock_ratio
FROM warehouse.fact_inventory_snapshot fi
JOIN warehouse.dim_date d ON fi.date_key = d.date_key
WHERE d.full_date = (SELECT MAX(full_date) FROM warehouse.dim_date)
"""

STOCK_VS_REORDER = """
SELECT
    dp.product_name,
    fi.stock_quantity,
    fi.reorder_point,
    fi.safety_stock,
    (fi.stock_quantity - fi.reorder_point) AS buffer
FROM warehouse.fact_inventory_snapshot fi
JOIN warehouse.dim_product dp ON fi.product_key = dp.product_key
JOIN warehouse.dim_date d ON fi.date_key = d.date_key
WHERE d.full_date = (SELECT MAX(full_date) FROM warehouse.dim_date)
ORDER BY buffer ASC
LIMIT 20
"""

WAREHOUSE_UTILIZATION = """
SELECT
    dw.warehouse_name,
    dw.region,
    dw.capacity,
    COALESCE(SUM(fi.stock_quantity), 0) AS current_stock,
    ROUND(COALESCE(SUM(fi.stock_quantity)::decimal / NULLIF(dw.capacity, 0) * 100, 0), 1) AS utilization_pct
FROM warehouse.dim_warehouse dw
LEFT JOIN warehouse.fact_inventory_snapshot fi ON dw.warehouse_key = fi.warehouse_key
LEFT JOIN warehouse.dim_date d ON fi.date_key = d.date_key
    AND d.full_date = (SELECT MAX(full_date) FROM warehouse.dim_date)
GROUP BY dw.warehouse_name, dw.region, dw.capacity
ORDER BY utilization_pct DESC
"""

LOW_STOCK_ALERTS = """
SELECT
    dp.product_name,
    dp.category,
    dp.sub_category,
    fi.stock_quantity,
    fi.reorder_point,
    (fi.reorder_point - fi.stock_quantity) AS deficit,
    dw.warehouse_name
FROM warehouse.fact_inventory_snapshot fi
JOIN warehouse.dim_product dp ON fi.product_key = dp.product_key
JOIN warehouse.dim_warehouse dw ON fi.warehouse_key = dw.warehouse_key
JOIN warehouse.dim_date d ON fi.date_key = d.date_key
WHERE d.full_date = (SELECT MAX(full_date) FROM warehouse.dim_date)
    AND fi.stock_quantity < fi.reorder_point
ORDER BY deficit DESC
"""

# ─── Fulfillment ────────────────────────────────────────────────────

FULFILLMENT_KPIS = """
SELECT
    COUNT(*) AS total_shipments,
    COALESCE(AVG(delivery_days), 0) AS avg_delivery_days,
    COUNT(CASE WHEN UPPER(fulfillment_status) = 'ON-TIME' THEN 1 END) AS on_time_count,
    COUNT(CASE WHEN UPPER(fulfillment_status) = 'LATE' THEN 1 END) AS late_count
FROM warehouse.fact_fulfillment
"""

FULFILLMENT_STATUS_RATIO = """
SELECT
    fulfillment_status,
    COUNT(*) AS count
FROM warehouse.fact_fulfillment
GROUP BY fulfillment_status
"""

DELIVERY_BY_SHIP_MODE = """
SELECT
    dsm.ship_mode_name,
    AVG(ff.delivery_days) AS avg_delivery_days,
    COUNT(*) AS shipment_count,
    COUNT(CASE WHEN UPPER(ff.fulfillment_status) = 'ON-TIME' THEN 1 END) AS on_time_count
FROM warehouse.fact_fulfillment ff
JOIN warehouse.dim_ship_mode dsm ON ff.ship_mode_key = dsm.ship_mode_key
GROUP BY dsm.ship_mode_name
ORDER BY avg_delivery_days DESC
"""

LATE_BY_REGION = """
SELECT
    dl.region,
    COUNT(*) AS total_shipments,
    COUNT(CASE WHEN UPPER(ff.fulfillment_status) = 'LATE' THEN 1 END) AS late_shipments,
    ROUND(
        COUNT(CASE WHEN UPPER(ff.fulfillment_status) = 'LATE' THEN 1 END)::decimal
        / NULLIF(COUNT(*), 0) * 100, 1
    ) AS late_pct
FROM warehouse.fact_fulfillment ff
JOIN warehouse.dim_location dl ON ff.location_key = dl.location_key
GROUP BY dl.region
ORDER BY late_pct DESC
"""

MONTHLY_FULFILLMENT_TREND = """
SELECT
    d.year, d.month, d.full_date,
    AVG(ff.delivery_days) AS avg_delivery_days,
    COUNT(CASE WHEN UPPER(ff.fulfillment_status) = 'ON-TIME' THEN 1 END) AS on_time,
    COUNT(CASE WHEN UPPER(ff.fulfillment_status) = 'LATE' THEN 1 END) AS late
FROM warehouse.fact_fulfillment ff
JOIN warehouse.dim_date d ON ff.order_date_key = d.date_key
GROUP BY d.year, d.month, d.full_date
ORDER BY d.full_date
"""

# ─── Customer Analytics ─────────────────────────────────────────────

TOP_CUSTOMERS = """
SELECT
    dc.customer_name,
    dc.segment,
    COUNT(DISTINCT fs.order_id) AS order_count,
    SUM(fs.sales) AS total_sales,
    SUM(fs.profit) AS total_profit,
    SUM(fs.quantity) AS total_qty
FROM warehouse.fact_sales fs
JOIN warehouse.dim_customer dc ON fs.customer_key = dc.customer_key
GROUP BY dc.customer_name, dc.segment
ORDER BY total_sales DESC
LIMIT 20
"""

CUSTOMER_SEGMENT_SUMMARY = """
SELECT
    dc.segment,
    COUNT(DISTINCT dc.customer_key) AS customer_count,
    COUNT(DISTINCT fs.order_id) AS order_count,
    SUM(fs.sales) AS total_sales,
    SUM(fs.profit) AS total_profit,
    SUM(fs.sales) / NULLIF(COUNT(DISTINCT dc.customer_key), 0) AS sales_per_customer,
    SUM(fs.sales) / NULLIF(COUNT(DISTINCT fs.order_id), 0) AS avg_order_value
FROM warehouse.fact_sales fs
JOIN warehouse.dim_customer dc ON fs.customer_key = dc.customer_key
GROUP BY dc.segment
ORDER BY total_sales DESC
"""

CUSTOMER_MONTHLY_TREND = """
SELECT
    d.year, d.month,
    COUNT(DISTINCT dc.customer_key) AS active_customers,
    COUNT(DISTINCT fs.order_id) AS orders,
    SUM(fs.sales) AS sales
FROM warehouse.fact_sales fs
JOIN warehouse.dim_customer dc ON fs.customer_key = dc.customer_key
JOIN warehouse.dim_date d ON fs.date_key = d.date_key
GROUP BY d.year, d.month
ORDER BY d.year, d.month
"""

# ─── Product Performance ────────────────────────────────────────────

PRODUCT_CATEGORY_SUMMARY = """
SELECT
    dp.category,
    dp.sub_category,
    COUNT(DISTINCT dp.product_key) AS product_count,
    SUM(fs.sales) AS total_sales,
    SUM(fs.profit) AS total_profit,
    SUM(fs.quantity) AS total_qty,
    COUNT(DISTINCT fs.order_id) AS order_count,
    ROUND(SUM(fs.profit) / NULLIF(SUM(fs.sales), 0) * 100, 1) AS margin_pct
FROM warehouse.fact_sales fs
JOIN warehouse.dim_product dp ON fs.product_key = dp.product_key
GROUP BY dp.category, dp.sub_category
ORDER BY total_sales DESC
"""

DISCOUNT_IMPACT = """
SELECT
    CASE
        WHEN fs.discount = 0 THEN '0%'
        WHEN fs.discount <= 0.1 THEN '1-10%'
        WHEN fs.discount <= 0.2 THEN '11-20%'
        WHEN fs.discount <= 0.3 THEN '21-30%'
        WHEN fs.discount <= 0.4 THEN '31-40%'
        ELSE '40%+'
    END AS discount_range,
    COUNT(*) AS transaction_count,
    SUM(fs.sales) AS total_sales,
    SUM(fs.profit) AS total_profit,
    ROUND(AVG(fs.profit / NULLIF(fs.sales, 0)) * 100, 1) AS avg_margin_pct
FROM warehouse.fact_sales fs
GROUP BY discount_range
ORDER BY discount_range
"""

SALES_BY_SUBCATEGORY = """
SELECT
    dp.sub_category,
    dp.category,
    SUM(fs.sales) AS sales,
    SUM(fs.profit) AS profit,
    SUM(fs.quantity) AS quantity
FROM warehouse.fact_sales fs
JOIN warehouse.dim_product dp ON fs.product_key = dp.product_key
GROUP BY dp.sub_category, dp.category
ORDER BY sales DESC
"""

TOP_PRODUCTS_DETAILED = """
SELECT
    dp.product_name,
    dp.category,
    dp.sub_category,
    SUM(fs.sales) AS sales,
    SUM(fs.profit) AS profit,
    SUM(fs.quantity) AS quantity,
    COUNT(DISTINCT fs.order_id) AS orders,
    ROUND(AVG(fs.discount) * 100, 1) AS avg_discount_pct
FROM warehouse.fact_sales fs
JOIN warehouse.dim_product dp ON fs.product_key = dp.product_key
GROUP BY dp.product_name, dp.category, dp.sub_category
ORDER BY sales DESC
LIMIT 50
"""

# ─── Filter helpers ─────────────────────────────────────────────────

DATE_RANGE = """
SELECT MIN(full_date) AS min_date, MAX(full_date) AS max_date
FROM warehouse.dim_date
"""

DISTINCT_CATEGORIES = "SELECT DISTINCT category FROM warehouse.dim_product ORDER BY category"
DISTINCT_REGIONS = "SELECT DISTINCT region FROM warehouse.dim_location ORDER BY region"
DISTINCT_SEGMENTS = "SELECT DISTINCT segment FROM warehouse.dim_customer ORDER BY segment"
