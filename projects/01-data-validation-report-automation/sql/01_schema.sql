-- =============================================================================
-- Project 01: Data Validation & Report Automation
-- Schema definition for SQLite / ANSI SQL reconciliation workspace
-- =============================================================================

DROP TABLE IF EXISTS orders_erp;
DROP TABLE IF EXISTS payments_gateway;

CREATE TABLE orders_erp (
    order_id       TEXT,
    customer_id    TEXT,
    order_date     TEXT,
    order_amount   REAL,
    currency       TEXT,
    region         TEXT,
    sales_channel  TEXT,
    order_status   TEXT
);

CREATE TABLE payments_gateway (
    transaction_id     TEXT,
    order_id           TEXT,
    customer_id        TEXT,
    settlement_date    TEXT,
    settled_amount     REAL,
    currency           TEXT,
    payment_method     TEXT,
    settlement_status  TEXT,
    gateway_fee        REAL
);

CREATE INDEX IF NOT EXISTS idx_orders_erp_order_id
    ON orders_erp (order_id);

CREATE INDEX IF NOT EXISTS idx_payments_gw_order_id
    ON payments_gateway (order_id);
