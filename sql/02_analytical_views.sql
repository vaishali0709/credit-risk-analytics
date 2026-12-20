USE credit_risk_analytics;

CREATE OR REPLACE VIEW v_portfolio_kpis AS
SELECT COUNT(*) AS customers,
       SUM(d.default_next_month) AS defaults,
       ROUND(100.0 * AVG(d.default_next_month), 2) AS default_rate_pct,
       ROUND(AVG(c.credit_limit_ntd), 2) AS avg_credit_limit_ntd
FROM customers AS c
JOIN default_outcomes AS d USING (client_id);

CREATE OR REPLACE VIEW v_default_by_september_status AS
SELECT s.status_code, COUNT(*) AS customers,
       SUM(d.default_next_month) AS defaults,
       ROUND(100.0 * AVG(d.default_next_month), 2) AS default_rate_pct
FROM repayment_status AS s
JOIN default_outcomes AS d USING (client_id)
WHERE s.month_slot = 1
GROUP BY s.status_code;

CREATE OR REPLACE VIEW v_default_by_limit_band AS
SELECT CASE WHEN c.credit_limit_ntd <= 50000 THEN 'Up to 50K'
            WHEN c.credit_limit_ntd <= 100000 THEN '50K-100K'
            WHEN c.credit_limit_ntd <= 200000 THEN '100K-200K'
            ELSE 'Above 200K' END AS limit_band,
       COUNT(*) AS customers,
       SUM(d.default_next_month) AS defaults,
       ROUND(100.0 * AVG(d.default_next_month), 2) AS default_rate_pct
FROM customers AS c
JOIN default_outcomes AS d USING (client_id)
GROUP BY limit_band;

CREATE OR REPLACE VIEW v_two_plus_delay_history AS
SELECT c.client_id,
       SUM(CASE WHEN s.status_code >= 2 THEN 1 ELSE 0 END) AS months_2plus_delay,
       MAX(CASE WHEN s.month_slot = 1 THEN s.status_code END) AS september_status,
       d.default_next_month
FROM customers AS c
JOIN repayment_status AS s USING (client_id)
JOIN default_outcomes AS d USING (client_id)
GROUP BY c.client_id, d.default_next_month;
