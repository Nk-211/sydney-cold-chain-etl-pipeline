-- name: overview
SELECT COUNT(*) AS deliveries,
       SUM(is_spoiled) AS breaches,
       ROUND(100.0 * SUM(is_spoiled) / COUNT(is_spoiled), 1) AS breach_rate_pct,
       ROUND(SUM(CASE WHEN is_spoiled = 1 THEN cargo_value_aud END), 0) AS cargo_at_risk_aud
FROM fact_deliveries;

-- name: trucks
WITH t AS (
    SELECT d.truck_id,
           COUNT(*) AS deliveries,
           SUM(f.is_spoiled) AS breaches,
           ROUND(100.0 * SUM(f.is_spoiled) / COUNT(f.is_spoiled), 1) AS breach_rate_pct,
           ROUND(COALESCE(SUM(CASE WHEN f.is_spoiled = 1 THEN f.cargo_value_aud END), 0), 0) AS cargo_at_risk_aud
    FROM fact_deliveries f
    JOIN dim_trucks d USING (truck_key)
    GROUP BY d.truck_id
)
SELECT RANK() OVER (ORDER BY cargo_at_risk_aud DESC) AS risk_rank, t.*,
       ROUND(100.0 * SUM(cargo_at_risk_aud) OVER (ORDER BY cargo_at_risk_aud DESC)
             / SUM(cargo_at_risk_aud) OVER (), 1) AS running_share_pct
FROM t
ORDER BY risk_rank;

-- name: suburbs
SELECT s.suburb_name,
       COUNT(*) AS deliveries,
       SUM(f.is_spoiled) AS breaches,
       ROUND(100.0 * SUM(f.is_spoiled) / COUNT(f.is_spoiled), 1) AS breach_rate_pct,
       ROUND(AVG(f.delivery_duration_mins), 0) AS avg_trip_mins
FROM fact_deliveries f
JOIN dim_suburbs s USING (suburb_key)
GROUP BY s.suburb_name
ORDER BY breach_rate_pct DESC;

-- name: daily
WITH d AS (
    SELECT delivery_date, COUNT(*) AS deliveries, SUM(is_spoiled) AS breaches
    FROM fact_deliveries
    GROUP BY delivery_date
)
SELECT delivery_date, deliveries, breaches,
       ROUND(100.0 * SUM(breaches) OVER (ORDER BY delivery_date ROWS 6 PRECEDING)
             / SUM(deliveries) OVER (ORDER BY delivery_date ROWS 6 PRECEDING), 1) AS rate_7day_pct
FROM d
ORDER BY delivery_date;
