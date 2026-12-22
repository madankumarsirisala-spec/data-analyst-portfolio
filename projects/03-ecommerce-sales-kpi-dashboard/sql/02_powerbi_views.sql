-- =============================================================================
-- Project 03: E-commerce Sales KPI Dashboard
-- Power BI-Ready Analytical Views (Star-Schema Convenience Layer)
-- =============================================================================

DROP VIEW IF EXISTS vw_sales_enriched;
CREATE VIEW vw_sales_enriched AS
SELECT
    o.order_id,
    o.order_date,
    SUBSTR(o.order_date, 1, 7) AS year_month,
    o.customer_id,
    c.region,
    c.city,
    c.segment AS customer_segment,
    o.product_id,
    p.product_name,
    p.category,
    o.quantity,
    o.gross_revenue,
    o.discount_amount,
    o.net_revenue,
    o.cogs,
    ROUND(o.net_revenue - o.cogs, 2) AS gross_profit,
    o.sales_channel,
    o.payment_method,
    o.order_status,
    s.carrier,
    s.delivery_status,
    COALESCE(s.delay_days, 0) AS delay_days
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
LEFT JOIN shipments s ON o.order_id = s.order_id;

DROP VIEW IF EXISTS vw_carrier_exceptions;
CREATE VIEW vw_carrier_exceptions AS
SELECT
    s.carrier,
    c.region,
    COUNT(*) AS shipments,
    SUM(CASE WHEN s.delivery_status = 'Delayed' THEN 1 ELSE 0 END) AS delayed_shipments,
    ROUND(SUM(CASE WHEN s.delivery_status = 'Delayed' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS delay_rate_pct,
    ROUND(AVG(CASE WHEN s.delivery_status = 'Delayed' THEN s.delay_days END), 2) AS avg_late_days
FROM shipments s
JOIN orders o ON s.order_id = o.order_id
JOIN customers c ON o.customer_id = c.customer_id
GROUP BY s.carrier, c.region;
