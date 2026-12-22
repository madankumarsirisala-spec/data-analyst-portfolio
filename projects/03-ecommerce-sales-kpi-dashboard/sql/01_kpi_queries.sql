-- =============================================================================
-- Project 03: E-commerce Sales KPI Dashboard
-- SQL KPI Queries (CTEs, Joins, Window Functions, Aggregations)
-- Target metrics: Order Volume, Revenue, AOV, Repeat-Customer Rate, Delivery Delays
-- =============================================================================

-- 1. Executive Summary KPIs (Headline Scorecard)
WITH customer_order_counts AS (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id) AS completed_orders
    FROM orders
    WHERE order_status = 'Delivered'
    GROUP BY customer_id
),
delivery_stats AS (
    SELECT
        COUNT(*) AS total_shipments,
        SUM(CASE WHEN delivery_status = 'Delayed' THEN 1 ELSE 0 END) AS delayed_shipments,
        ROUND(AVG(delay_days), 2) AS avg_delay_days_all,
        ROUND(AVG(CASE WHEN delivery_status = 'Delayed' THEN delay_days END), 2) AS avg_delay_days_when_late
    FROM shipments
)
SELECT
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(CASE WHEN o.order_status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_orders,
    ROUND(SUM(CASE WHEN o.order_status = 'Delivered' THEN o.net_revenue ELSE 0 END), 2) AS net_revenue_inr,
    ROUND(SUM(CASE WHEN o.order_status = 'Delivered' THEN o.gross_revenue ELSE 0 END), 2) AS gross_revenue_inr,
    ROUND(
        SUM(CASE WHEN o.order_status = 'Delivered' THEN o.net_revenue ELSE 0 END) * 1.0
        / NULLIF(SUM(CASE WHEN o.order_status = 'Delivered' THEN 1 ELSE 0 END), 0),
        2
    ) AS aov_inr,
    ROUND(
        SUM(CASE WHEN o.order_status = 'Delivered' THEN (o.net_revenue - o.cogs) ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN o.order_status = 'Delivered' THEN o.net_revenue ELSE 0 END), 0),
        2
    ) AS gross_margin_pct,
    (SELECT ROUND(SUM(CASE WHEN completed_orders >= 2 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2)
     FROM customer_order_counts) AS repeat_customer_rate_pct,
    (SELECT ROUND(delayed_shipments * 100.0 / total_shipments, 2) FROM delivery_stats) AS delivery_delay_rate_pct,
    (SELECT avg_delay_days_when_late FROM delivery_stats) AS avg_delay_days_when_late
FROM orders o;


-- 2. Monthly Revenue, Orders, AOV & MoM Growth (Window Function LAG)
WITH monthly AS (
    SELECT
        SUBSTR(o.order_date, 1, 7) AS year_month,
        COUNT(DISTINCT o.order_id) AS total_orders,
        SUM(CASE WHEN o.order_status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_orders,
        ROUND(SUM(CASE WHEN o.order_status = 'Delivered' THEN o.net_revenue ELSE 0 END), 2) AS net_revenue,
        ROUND(
            SUM(CASE WHEN o.order_status = 'Delivered' THEN o.net_revenue ELSE 0 END)
            / NULLIF(SUM(CASE WHEN o.order_status = 'Delivered' THEN 1 ELSE 0 END), 0),
            2
        ) AS aov,
        ROUND(
            SUM(CASE WHEN s.delivery_status = 'Delayed' THEN 1 ELSE 0 END) * 100.0
            / NULLIF(COUNT(s.shipment_id), 0),
            2
        ) AS delay_rate_pct
    FROM orders o
    LEFT JOIN shipments s ON o.order_id = s.order_id
    GROUP BY SUBSTR(o.order_date, 1, 7)
)
SELECT
    year_month,
    total_orders,
    delivered_orders,
    net_revenue,
    aov,
    delay_rate_pct,
    ROUND(
        (net_revenue - LAG(net_revenue) OVER (ORDER BY year_month)) * 100.0
        / NULLIF(LAG(net_revenue) OVER (ORDER BY year_month), 0),
        2
    ) AS mom_revenue_growth_pct
FROM monthly
ORDER BY year_month;


-- 3. Performance by Region & Category
SELECT
    c.region,
    p.category,
    COUNT(DISTINCT o.order_id) AS order_volume,
    ROUND(SUM(CASE WHEN o.order_status = 'Delivered' THEN o.net_revenue ELSE 0 END), 2) AS net_revenue,
    ROUND(
        SUM(CASE WHEN o.order_status = 'Delivered' THEN o.net_revenue ELSE 0 END)
        / NULLIF(SUM(CASE WHEN o.order_status = 'Delivered' THEN 1 ELSE 0 END), 0),
        2
    ) AS aov,
    ROUND(
        SUM(CASE WHEN s.delivery_status = 'Delayed' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(s.shipment_id), 0),
        2
    ) AS delay_rate_pct
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
LEFT JOIN shipments s ON o.order_id = s.order_id
GROUP BY c.region, p.category
ORDER BY c.region, net_revenue DESC;


-- 4. Delivery Delay Exceptions by Carrier & Region
SELECT
    s.carrier,
    c.region,
    COUNT(*) AS total_shipments,
    SUM(CASE WHEN s.delivery_status = 'Delayed' THEN 1 ELSE 0 END) AS delayed_shipments,
    ROUND(
        SUM(CASE WHEN s.delivery_status = 'Delayed' THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
        2
    ) AS delay_rate_pct,
    ROUND(AVG(CASE WHEN s.delivery_status = 'Delayed' THEN s.delay_days END), 2) AS avg_late_days,
    RANK() OVER (ORDER BY SUM(CASE WHEN s.delivery_status = 'Delayed' THEN 1 ELSE 0 END) * 1.0 / COUNT(*) DESC) AS worst_delay_rank
FROM shipments s
JOIN orders o ON s.order_id = o.order_id
JOIN customers c ON o.customer_id = c.customer_id
GROUP BY s.carrier, c.region
ORDER BY delay_rate_pct DESC;


-- 5. Top 10 Products by Net Revenue
SELECT
    p.product_id,
    p.product_name,
    p.category,
    SUM(o.quantity) AS units_sold,
    ROUND(SUM(o.net_revenue), 2) AS net_revenue,
    ROUND(SUM(o.net_revenue - o.cogs), 2) AS gross_profit,
    ROUND(SUM(o.net_revenue - o.cogs) * 100.0 / NULLIF(SUM(o.net_revenue), 0), 2) AS margin_pct
FROM orders o
JOIN products p ON o.product_id = p.product_id
WHERE o.order_status = 'Delivered'
GROUP BY p.product_id, p.product_name, p.category
ORDER BY net_revenue DESC
LIMIT 10;
