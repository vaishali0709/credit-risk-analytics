USE credit_risk_analytics;

-- 1 | Core KPIs (30,000 records / 6,636 default / 22.12% on official source)
SELECT * FROM v_portfolio_kpis;

-- 2 | Who has higher historical default rates by September repayment status?
SELECT * FROM v_default_by_september_status ORDER BY status_code;

-- 3 | Limits and observed default: not causal evidence
SELECT * FROM v_default_by_limit_band ORDER BY default_rate_pct DESC;

-- 4 | Frequency of 2+ months delays across six observations
SELECT months_2plus_delay, COUNT(*) AS customers,
       SUM(default_next_month) AS defaults,
       ROUND(100 * AVG(default_next_month), 2) AS default_rate_pct
FROM v_two_plus_delay_history
GROUP BY months_2plus_delay ORDER BY months_2plus_delay;

-- 5 | Repayment trends via window function. Chronological date ordering.
WITH change_history AS (
  SELECT client_id, observation_month, status_code,
         LAG(status_code) OVER(PARTITION BY client_id ORDER BY observation_month) AS previous_status
  FROM repayment_status
)
SELECT observation_month, COUNT(*) AS customers_with_prior_month,
       SUM(CASE WHEN status_code >= 2 AND previous_status < 2 THEN 1 ELSE 0 END) AS entered_2plus_delay,
       SUM(CASE WHEN status_code < 2 AND previous_status >= 2 THEN 1 ELSE 0 END) AS exited_2plus_delay
FROM change_history WHERE previous_status IS NOT NULL
GROUP BY observation_month ORDER BY observation_month;

-- 6 | Risk-ranked LIMIT segments with window functions and minimum population.
WITH segments AS (
  SELECT CASE WHEN credit_limit_ntd <= 50000 THEN 'Up to 50K'
              WHEN credit_limit_ntd <= 100000 THEN '50K-100K'
              WHEN credit_limit_ntd <= 200000 THEN '100K-200K'
              ELSE 'Above 200K' END AS band,
         default_next_month
  FROM customers JOIN default_outcomes USING(client_id)
), band_metrics AS (
  SELECT band, COUNT(*) AS customers, ROUND(100 * AVG(default_next_month), 2) AS default_rate_pct
  FROM segments GROUP BY band
)
SELECT *, DENSE_RANK() OVER(ORDER BY default_rate_pct DESC) AS risk_rank
FROM band_metrics WHERE customers >= 100 ORDER BY risk_rank;

-- 7 | Data quality: empty joins and children?
SELECT (SELECT COUNT(*) FROM raw_credit_clients) AS raw_count,
       (SELECT COUNT(*) FROM customers) AS customer_count,
       (SELECT COUNT(*) FROM default_outcomes) AS outcome_count,
       (SELECT COUNT(*) FROM repayment_status) AS status_count,
       (SELECT COUNT(*) FROM bill_statements) AS bill_count,
       (SELECT COUNT(*) FROM payments) AS payment_count;

-- 8 | Undefined demographic values (do not delete)
SELECT SUM(education_code NOT IN (1,2,3,4)) AS undocumented_education,
       SUM(marriage_code NOT IN (1,2,3)) AS undocumented_marriage
FROM customers;

-- 9 | Compare Python source calculations against MySQL output; no mismatch expected
SELECT ROUND(100 * AVG(default_next_month), 2) AS raw_default_rate_pct
FROM raw_credit_clients;

-- 10 | Explain performance for query/index learning
EXPLAIN SELECT status_code, COUNT(*)
FROM repayment_status WHERE observation_month = '2005-09-01'
GROUP BY status_code;
