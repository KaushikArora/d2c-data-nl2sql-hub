-- BigQuery / Snowflake / Metabase BI KPI Queries for D2C Growth, Product & Supply Chain

-- 1. Monthly Cohort Retention & Repeat Revenue Share
WITH customer_first_order AS (
    SELECT
        customer_id,
        DATE_TRUNC('month', MIN(order_date)) AS cohort_month
    FROM fact_orders
    GROUP BY customer_id
)
SELECT
    c.cohort_month,
    DATE_TRUNC('month', o.order_date) AS order_month,
    COUNT(DISTINCT o.customer_id) AS active_customers,
    ROUND(SUM(o.net_revenue), 2) AS cohort_revenue
FROM fact_orders o
JOIN customer_first_order c ON o.customer_id = c.customer_id
GROUP BY 1, 2
ORDER BY 1, 2;

-- 2. Category Performance & Repeat Purchase Rate (Skincare vs. Haircare vs. Wellness)
SELECT
    category,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(SUM(net_revenue), 2) AS total_revenue,
    ROUND(AVG(net_revenue), 2) AS aov,
    ROUND(100.0 * AVG(CASE WHEN is_repeat_order THEN 1 ELSE 0 END), 2) AS repeat_order_rate_pct
FROM fact_orders
GROUP BY category
ORDER BY total_revenue DESC;
