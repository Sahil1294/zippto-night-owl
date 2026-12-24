-- Q1 Delivered orders after cleaning (16 weeks)
SELECT count(*) AS delivered_orders FROM orders;

-- Q2 Net GMV by city since launch
SELECT city, round(sum(gmv),2) AS gmv, round(sum(refunded_gmv),2) AS refunds,
       round(sum(gmv - refunded_gmv),2) AS net_gmv
FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;

-- Q3 Night share of orders since launch
SELECT round(100.0 * avg(is_night::INT), 2) AS night_share_pct FROM orders WHERE since_launch;

-- Q4 AOV night vs day since launch
SELECT is_night, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;

-- Q5 On-time % night vs day since launch
SELECT is_night, round(100.0*avg(on_time::INT),2) AS on_time_pct
FROM orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;

-- Q6 Contribution margin per order night vs day since launch
WITH o AS (
  SELECT is_night, count(*) AS n, sum(net_revenue - rider_cost - packaging_cost) AS cm
  FROM orders WHERE since_launch GROUP BY is_night),
s AS (SELECT sum(store_cost) AS store_cost FROM store_nights)
SELECT is_night, n AS orders,
       round((cm - CASE WHEN is_night THEN store_cost ELSE 0 END) / n, 2) AS cm_per_order
FROM o, s ORDER BY is_night DESC;

-- Q7 Night contribution margin per order by city (most negative first)
WITH o AS (
  SELECT city, count(*) AS n, sum(net_revenue - rider_cost - packaging_cost) AS cm
  FROM orders WHERE since_launch AND is_night GROUP BY city),
s AS (SELECT city, sum(store_cost) AS store_cost FROM store_nights GROUP BY city)
SELECT city, n AS night_orders, round((cm - store_cost)/n, 2) AS cm_per_night_order
FROM o JOIN s USING (city) ORDER BY cm_per_night_order;

-- Q8 Night repeat rate since launch
WITH c AS (SELECT customer_id, count(*) AS n FROM orders WHERE since_launch AND is_night GROUP BY 1)
SELECT count(*) AS night_customers, count(*) FILTER (n >= 2) AS repeaters,
       round(100.0 * count(*) FILTER (n >= 2) / count(*), 2) AS repeat_rate_pct FROM c;

-- Q9 Refund rate night vs day since launch (refund attributed to the original order)
SELECT is_night, round(100.0*sum(refunded_gmv)/sum(gmv), 3) AS refund_rate_pct
FROM orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;

-- Q10 Duplicate order rows removed
SELECT (SELECT count(*) FROM typed) - (SELECT count(*) FROM deduped) AS duplicate_rows_removed;

-- Q11 Raw rows stamped in UTC
SELECT count(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z';

-- Q12 Night orders per assigned user since launch, by experiment group
WITH users AS (SELECT experiment_group, count(*) AS assigned FROM raw_experiment GROUP BY 1),
o AS (SELECT experiment_group, count(*) AS night_orders FROM orders
      WHERE since_launch AND is_night GROUP BY 1),
x AS (SELECT u.experiment_group, assigned, night_orders, night_orders*1.0/assigned AS per_user
      FROM users u JOIN o USING (experiment_group))
SELECT experiment_group, assigned, night_orders, round(per_user,4) AS night_orders_per_user,
       round(100*(per_user / max(per_user) FILTER (experiment_group='control') OVER () - 1), 2) AS lift_pct
FROM x ORDER BY experiment_group DESC;
