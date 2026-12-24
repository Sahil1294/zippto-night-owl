-- Cleaning. Input: raw_orders (every column as text), raw_stores, raw_rider_cost.
-- 1. Timestamps: legacy_pos stamps UTC (ends in Z); app stamps IST. Convert everything to IST first.
CREATE OR REPLACE TABLE typed AS
SELECT order_id, customer_id, store_id, rider_id, city AS city_raw, source_system, status,
       created_at LIKE '%Z' AS was_utc,
       CASE WHEN created_at LIKE '%Z'
            THEN strptime(created_at, '%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
            ELSE strptime(created_at, '%Y-%m-%d %H:%M:%S') END AS created_ist,
       gmv::DOUBLE AS gmv, discount::DOUBLE AS discount, delivery_fee::DOUBLE AS delivery_fee,
       promo_code, promised_minutes::INT AS promised_minutes,
       TRY_CAST(delivered_minutes AS DOUBLE) AS delivered_minutes,
       is_test = 'True' AS is_test
FROM raw_orders;

-- 2. Duplicates: one row per order_id (copies differ only in city spelling / source system).
CREATE OR REPLACE TABLE deduped AS
SELECT * FROM typed
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system, city_raw) = 1;

-- 3. Test orders out.  4. City spellings fixed from the store master (one city per store).
CREATE OR REPLACE TABLE clean_rows AS
SELECT d.* EXCLUDE (city_raw, is_test), s.city, s.night_enabled
FROM deduped d JOIN raw_stores s USING (store_id)
WHERE NOT d.is_test;

-- 5. Refunds: negative rows with id '<order_id>-R'. Attach to the original order.
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id, '-R$', '') AS order_id, -sum(gmv) AS refunded_gmv
FROM clean_rows WHERE status = 'REFUNDED' GROUP BY 1;

-- 6. Delivered orders, one row each, with costs.
CREATE OR REPLACE TABLE orders AS
SELECT o.order_id, o.customer_id, o.store_id, o.city, o.created_ist,
       hour(o.created_ist) AS hour_ist,
       hour(o.created_ist) < 4 AS is_night,
       o.created_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch,
       date_trunc('week', o.created_ist)::DATE AS week,
       CASE WHEN hour(o.created_ist) < 4 THEN '00-04 Night'
            WHEN hour(o.created_ist) < 12 THEN '04-12 Morning'
            WHEN hour(o.created_ist) < 17 THEN '12-17 Afternoon'
            WHEN hour(o.created_ist) < 22 THEN '17-22 Evening'
            ELSE '22-24 Late' END AS hour_band,
       coalesce(e.experiment_group, 'unassigned') AS experiment_group,
       o.gmv, o.discount, o.delivery_fee, o.promo_code,
       coalesce(r.refunded_gmv, 0) AS refunded_gmv,
       o.delivered_minutes <= o.promised_minutes AS on_time,
       0.22::DOUBLE * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
       c.rider_cost_per_order::DOUBLE AS rider_cost,
       7.0::DOUBLE AS packaging_cost
FROM clean_rows o
LEFT JOIN refunds r USING (order_id)
LEFT JOIN raw_experiment e USING (customer_id)
JOIN raw_rider_cost c ON c.hour::INT = hour(o.created_ist)
WHERE o.status = 'DELIVERED';

-- 7. Night store cost: every night-enabled store, every night since launch, orders or not.
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, n.night::DATE AS night,
       date_trunc('week', n.night)::DATE AS week, 2300.0::DOUBLE AS store_cost
FROM raw_stores s
CROSS JOIN range(TIMESTAMP '2026-09-28', TIMESTAMP '2026-11-23', INTERVAL 1 DAY) n(night)
WHERE s.night_enabled = 'True';
