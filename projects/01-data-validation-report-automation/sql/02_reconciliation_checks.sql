-- =============================================================================
-- Project 01: Data Validation & Report Automation
-- Reconciliation & Exception Flagging Queries (CTEs, Joins, Window Functions)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. Exception View: Unifies all record-level data quality & reconciliation
--    flags across ERP orders and Payment Gateway settlements.
-- -----------------------------------------------------------------------------
DROP VIEW IF EXISTS vw_reconciliation_exceptions;

CREATE VIEW vw_reconciliation_exceptions AS
WITH erp_tagged AS (
    SELECT
        order_id,
        customer_id,
        order_date,
        order_amount,
        currency,
        region,
        sales_channel,
        order_status,
        COUNT(*) OVER (PARTITION BY order_id) AS erp_dup_count,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY order_date, customer_id) AS erp_rn
    FROM orders_erp
),
gw_tagged AS (
    SELECT
        transaction_id,
        order_id,
        customer_id,
        settlement_date,
        settled_amount,
        currency,
        payment_method,
        settlement_status,
        gateway_fee,
        COUNT(*) OVER (PARTITION BY order_id) AS gw_dup_count,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY settlement_date, transaction_id) AS gw_rn
    FROM payments_gateway
),
-- SQLite-compatible FULL OUTER JOIN using LEFT JOIN + UNION ALL
full_reconciled AS (
    SELECT
        e.order_id                                       AS order_id,
        COALESCE(NULLIF(TRIM(e.customer_id), ''), g.customer_id) AS customer_id,
        e.customer_id                                    AS erp_customer_id,
        e.order_date,
        g.settlement_date,
        e.order_amount,
        g.settled_amount,
        ROUND(COALESCE(g.settled_amount, 0) - COALESCE(e.order_amount, 0), 2) AS amount_variance,
        e.currency                                       AS erp_currency,
        g.currency                                       AS gw_currency,
        e.region,
        e.sales_channel,
        g.payment_method,
        e.order_status,
        g.settlement_status,
        COALESCE(e.erp_dup_count, 0)                     AS erp_dup_count,
        COALESCE(g.gw_dup_count, 0)                      AS gw_dup_count,
        g.transaction_id
    FROM erp_tagged e
    LEFT JOIN gw_tagged g
        ON e.order_id = g.order_id
       AND e.erp_rn = 1
       AND g.gw_rn = 1
    WHERE e.erp_rn = 1

    UNION ALL

    SELECT
        g.order_id                                       AS order_id,
        g.customer_id                                    AS customer_id,
        NULL                                             AS erp_customer_id,
        NULL                                             AS order_date,
        g.settlement_date,
        NULL                                             AS order_amount,
        g.settled_amount,
        ROUND(COALESCE(g.settled_amount, 0), 2)          AS amount_variance,
        NULL                                             AS erp_currency,
        g.currency                                       AS gw_currency,
        NULL                                             AS region,
        NULL                                             AS sales_channel,
        g.payment_method,
        NULL                                             AS order_status,
        g.settlement_status,
        0                                                AS erp_dup_count,
        g.gw_dup_count,
        g.transaction_id
    FROM gw_tagged g
    LEFT JOIN erp_tagged e
        ON g.order_id = e.order_id
       AND e.erp_rn = 1
    WHERE g.gw_rn = 1
      AND e.order_id IS NULL
),
flagged AS (
    -- Missing in payment gateway
    SELECT order_id, customer_id, region, sales_channel, payment_method,
           order_amount, settled_amount, amount_variance,
           'MISSING_IN_GATEWAY' AS exception_type,
           'High' AS severity,
           'ERP order has no matching settlement record in payment gateway' AS details
    FROM full_reconciled
    WHERE transaction_id IS NULL

    UNION ALL

    -- Orphan gateway settlement
    SELECT order_id, customer_id, region, sales_channel, payment_method,
           order_amount, settled_amount, amount_variance,
           'ORPHAN_IN_GATEWAY' AS exception_type,
           'High' AS severity,
           'Payment gateway settlement has no matching ERP order' AS details
    FROM full_reconciled
    WHERE order_date IS NULL
      AND order_amount IS NULL
      AND order_status IS NULL
      AND erp_dup_count = 0

    UNION ALL

    -- Duplicate records in ERP
    SELECT order_id, customer_id, region, sales_channel, payment_method,
           order_amount, settled_amount, amount_variance,
           'DUPLICATE_ERP_RECORD' AS exception_type,
           'High' AS severity,
           'Order ID appears ' || erp_dup_count || ' times in ERP extract' AS details
    FROM full_reconciled
    WHERE erp_dup_count > 1

    UNION ALL

    -- Duplicate records in Gateway
    SELECT order_id, customer_id, region, sales_channel, payment_method,
           order_amount, settled_amount, amount_variance,
           'DUPLICATE_GATEWAY_RECORD' AS exception_type,
           'High' AS severity,
           'Order ID appears ' || gw_dup_count || ' times in gateway extract' AS details
    FROM full_reconciled
    WHERE gw_dup_count > 1

    UNION ALL

    -- Amount mismatch (tolerance > 0.01)
    SELECT order_id, customer_id, region, sales_channel, payment_method,
           order_amount, settled_amount, amount_variance,
           'AMOUNT_MISMATCH' AS exception_type,
           CASE WHEN ABS(amount_variance) >= 250 THEN 'High' ELSE 'Medium' END AS severity,
           'Variance of ' || amount_variance || ' between ERP and gateway' AS details
    FROM full_reconciled
    WHERE transaction_id IS NOT NULL
      AND erp_dup_count > 0
      AND order_amount IS NOT NULL
      AND settled_amount IS NOT NULL
      AND ABS(amount_variance) > 0.01

    UNION ALL

    -- Currency mismatch
    SELECT order_id, customer_id, region, sales_channel, payment_method,
           order_amount, settled_amount, amount_variance,
           'CURRENCY_MISMATCH' AS exception_type,
           'High' AS severity,
           'ERP currency (' || COALESCE(erp_currency, 'NULL') || ') != Gateway currency (' || COALESCE(gw_currency, 'NULL') || ')' AS details
    FROM full_reconciled
    WHERE transaction_id IS NOT NULL
      AND erp_dup_count > 0
      AND COALESCE(erp_currency, '') <> COALESCE(gw_currency, '')

    UNION ALL

    -- Missing/null required fields in ERP
    SELECT order_id, customer_id, region, sales_channel, payment_method,
           order_amount, settled_amount, amount_variance,
           'MISSING_ERP_FIELD' AS exception_type,
           'Medium' AS severity,
           'Mandatory ERP field is null/blank (customer_id, order_date, order_amount, or order_status)' AS details
    FROM full_reconciled
    WHERE erp_dup_count > 0
      AND (
           NULLIF(TRIM(erp_customer_id), '') IS NULL
        OR NULLIF(TRIM(order_date), '') IS NULL
        OR order_amount IS NULL
        OR NULLIF(TRIM(order_status), '') IS NULL
      )

    UNION ALL

    -- Missing/null required fields in Gateway
    SELECT order_id, customer_id, region, sales_channel, payment_method,
           order_amount, settled_amount, amount_variance,
           'MISSING_GATEWAY_FIELD' AS exception_type,
           'Medium' AS severity,
           'Mandatory gateway field is null/blank (settled_amount, settlement_date, or payment_method)' AS details
    FROM full_reconciled
    WHERE transaction_id IS NOT NULL
      AND (
           settled_amount IS NULL
        OR NULLIF(TRIM(settlement_date), '') IS NULL
        OR NULLIF(TRIM(payment_method), '') IS NULL
      )

    UNION ALL

    -- Settlement date precedes order date
    SELECT order_id, customer_id, region, sales_channel, payment_method,
           order_amount, settled_amount, amount_variance,
           'DATE_SEQUENCE_ANOMALY' AS exception_type,
           'Low' AS severity,
           'Settlement date (' || settlement_date || ') is earlier than order date (' || order_date || ')' AS details
    FROM full_reconciled
    WHERE NULLIF(TRIM(order_date), '') IS NOT NULL
      AND NULLIF(TRIM(settlement_date), '') IS NOT NULL
      AND settlement_date < order_date

    UNION ALL

    -- Status conflict: Cancelled in ERP but still marked Settled in Gateway
    SELECT order_id, customer_id, region, sales_channel, payment_method,
           order_amount, settled_amount, amount_variance,
           'STATUS_CONFLICT' AS exception_type,
           'High' AS severity,
           'ERP status (' || order_status || ') conflicts with gateway status (' || settlement_status || ')' AS details
    FROM full_reconciled
    WHERE order_status = 'Cancelled'
      AND settlement_status = 'Settled'
      AND transaction_id IS NOT NULL
)
SELECT * FROM flagged;


-- -----------------------------------------------------------------------------
-- 2. Summary Aggregation by Exception Type and Severity
-- -----------------------------------------------------------------------------
SELECT
    exception_type,
    severity,
    COUNT(*) AS exception_count,
    ROUND(SUM(ABS(COALESCE(amount_variance, 0))), 2) AS total_abs_variance_inr
FROM vw_reconciliation_exceptions
GROUP BY exception_type, severity
ORDER BY
    CASE severity WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
    exception_count DESC;
