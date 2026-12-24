# Zippto Night Owl: analysis report

## M6. CFO memo: Zippto night delivery

**Decision: don't keep nights as they are, and don't shut them everywhere.**

1. **End free night delivery now.**
2. **Keep nights in Bengaluru.**
3. **Give Mumbai 4 more weeks.** Keep it only if it averages at least 40 orders per store-night (break-even is about 37).
4. **Pause nights in Hyderabad and Gurugram.**

On the last 4 weeks' demand, this moves night contribution from about **-₹79,000 a week** (8-week average) to about **+₹10,000 a week**.

### Evidence

**1. Nights lose money today.** Each night order loses ₹21.52; each day order earns ₹97.17. Over 8 weeks nights lost ₹6.3 lakh. Rider cost is ₹58 at night against about ₹35 by day, and the store cost adds about ₹70 per night order.

**2. Free delivery buys orders that don't pay, and the effect faded.** It raised night orders per user by 14.9%, but cut night margin per assigned user by ₹12.48 (95% CI ₹10.80 to ₹14.16). The weekly lift fell from 37% in week 1 to 0% in week 8. It did not significantly raise the share of users who try night ordering.

**3. City density decides it** (all users paying the fee, last 4 weeks):

| City | Orders per store-night | Margin per night order | Per week |
|---|---|---|---|
| Bengaluru | 43 | +₹6.56 | +₹7,800 |
| Mumbai | 37 | +₹1.77 | +₹1,800 |
| Hyderabad | 22 | -₹41.42 | -₹25,300 |
| Gurugram | 21 | -₹46.00 | -₹27,600 |

### On "nights build a habit"
86% of night customers ordered twice or more, so a loyal core exists. But it isn't growing: about 32% of launch-week night customers order in any given later week, night orders per control-group user stayed flat (0.079 in week 1, 0.084 in week 8), and night customers did not order more by day.

### Risks
- **The city figures are estimates**, scaled from the control group, not a test of closing nights.
- **Savings assume the ₹2,300 store cost goes away** when a store stops opening at night.
- **Customers in paused cities may leave altogether.** This data can't measure that. Watch their daytime orders for 4 weeks.
- **Only 8 weeks of history**, so season and festival effects are unknown.
- **Night refunds are higher** (2.72% of GMV against 1.81%).


<div style="page-break-after: always"></div>

## M1. Data quality
| issue | rows_affected | fix | rows_before | rows_after |
|---|---|---|---|---|
| Duplicate order rows (same order_id) | 3702 | Keep one row per order_id | 340249 | 336547 |
| Test orders (is_test, customer C_TEST_QA, GMV 1) | 900 | Removed | 336547 | 335647 |
| Refunds stored as negative rows | 10005 | Moved to a refunds table, joined to the original order | 335647 | 325642 |
| Cancelled orders | 8661 | Excluded | 325642 | 316981 |
| UTC timestamps mixed with IST (legacy_pos) | 102224 | Added 5h30m before any date or hour logic | 340249 | 340249 |
| Non-standard city spellings | 102359 | City taken from the store master (13 spellings to 4) | 340249 | 340249 |

Raw rows: 340,249. Delivered orders after cleaning: 316,981.

Choices made:

- Duplicates share an order_id and differ only in city spelling or in which system logged them (the instant is identical). Deduplication runs before test-order removal, so 3,702 includes duplicated test rows.
- UTC rows are converted to IST before the night flag, the launch cutoff and the rider cost hour.
- A refund is counted against the hour and date of the original order, not the refund row (stamped 6 hours later).

## M2. Unit economics since launch
Net revenue = 22% of (GMV - discount) + delivery fee.

| Rs per order | day | night |
|---|---|---|
| gmv | 575.3 | 475.08 |
| discount | 11.73 | 10.84 |
| delivery_fee | 15.0 | 11.58 |
| net_revenue | 138.99 | 113.71 |
| rider_cost | 34.81 | 58.0 |
| packaging_cost | 7.0 | 7.0 |
| store_cost | 0.0 | 70.23 |
| margin | 97.17 | -21.52 |

Margin per order by hour band and city (night includes store cost):

| hour_band | Bengaluru | Gurugram | Hyderabad | Mumbai | All |
|---|---|---|---|---|---|
| 00-04 Night | -1.8 | -50.7 | -52.1 | -9.4 | -21.5 |
| 04-12 Morning | 97.7 | 98.1 | 96.9 | 97.6 | 97.6 |
| 12-17 Afternoon | 99.5 | 99.3 | 98.1 | 98.4 | 98.9 |
| 17-22 Evening | 97.0 | 98.0 | 98.0 | 97.7 | 97.6 |
| 22-24 Late | 88.9 | 90.3 | 91.4 | 90.4 | 90.0 |
| All | 80.1 | 72.6 | 72.5 | 79.2 | 77.1 |

**Night orders are not margin-positive.** Following the cost sheet, refunds do not reduce net revenue. If they did (22% of refunded GMV), night would be -24.36 and day 94.88.

Night on-time is higher partly because the night promise is 15 minutes against 10 by day. Average delivery took 12.5 minutes at night and 9.1 by day, so nights are slower.

## M4. Experiment: free night delivery
42,000 customers assigned on 28 September: 21,098 free delivery, 20,902 control. Unit of analysis is the assigned customer, including those who never ordered.

**Randomisation.** Split is consistent with 50/50 (chi-square p = 0.34). City mix does not differ (p = 0.49). Orders and margin before launch do not differ. Days since signup differ by 3 days (253.6 against 256.6, p = 0.009), a very small gap.

| metric | free_delivery | control | difference | ci_low | ci_high | p_value |
|---|---|---|---|---|---|---|
| Conversion: share with 1+ night order | 0.2153 | 0.2118 | 0.0035 | -0.0043 | 0.0114 | 0.377 |
| Night orders per assigned user | 0.7467 | 0.6501 | 0.0966 | 0.067 | 0.1262 | <0.001 |
| Night orders per night user (post-treatment subset) | 3.4685 | 3.0703 | 0.3982 | 0.3291 | 0.4674 | <0.001 |
| Night AOV (Rs) | 475.5359 | 474.5427 | 0.9932 | -4.2066 | 6.193 | 0.708 |
| AOV, all orders (Rs) | 558.5882 | 558.1477 | 0.4405 | -2.1327 | 3.0137 | 0.737 |
| Night margin per night order, before store cost (Rs) | 37.2584 | 61.9853 | -24.7269 | -25.8681 | -23.5857 | <0.001 |
| Night margin per assigned user, before store cost (Rs) | 27.8211 | 40.2984 | -12.4774 | -14.1554 | -10.7993 | <0.001 |
| Total margin per assigned user, before store cost (Rs) | 364.3706 | 371.8357 | -7.465 | -13.772 | -1.158 | 0.02 |
| Day orders per assigned user (cannibalisation) | 3.4539 | 3.4213 | 0.0326 | -0.026 | 0.0912 | 0.275 |
| PRE-launch orders per user (balance check) | 3.4076 | 3.4141 | -0.0065 | -0.0648 | 0.0517 | 0.826 |
| PRE-launch margin per user (balance check) | 331.3982 | 333.5692 | -2.171 | -8.2573 | 3.9153 | 0.484 |

Per-order metrics use customer-clustered errors. Margin here is before the fixed night store cost, which is not assigned by user.

**Reading.** Free delivery raised night orders per user by 14.9% (roughly 10% to 19%). It did not significantly change conversion, AOV or day orders. It lowered margin per user.

**Novelty effect: yes.**

| launch_week | lift_pct | lift_low | lift_high |
|---|---|---|---|
| 1 | 36.6 | 28.0 | 45.1 |
| 2 | 27.2 | 18.9 | 35.5 |
| 3 | 12.0 | 4.3 | 19.8 |
| 4 | 14.4 | 6.5 | 22.4 |
| 5 | 10.2 | 2.3 | 18.1 |
| 6 | 12.5 | 4.7 | 20.3 |
| 7 | 7.5 | -0.4 | 15.3 |
| 8 | -0.0 | -7.5 | 7.4 |

The lift falls by about 4 points a week (p = 0.002) and is zero in week 8.

**Could this be wrong?** The 8-week average overstates the lasting effect. Eight weeks cannot show whether the zero lift holds. Customers in both groups share riders and stores, which could affect each other. Several metrics were tested, so borderline p-values (total margin, p = 0.02) deserve less weight than the night margin result.

## M5. Dashboard
Live dashboard: <https://zippto-night-owl-6z6oummrftpgdzrftexy6f.streamlit.app> (code in `app.py`).

## M7. AI judgment


**Where AI helped.** An AI assistant (Claude) profiled the raw data and drafted the cleaning SQL, the 12 queries, the experiment analysis, the dashboard, this report and the CFO memo.

**How the output was checked.**

- All 12 answers were recomputed in pandas from the raw files (`src/verify.py`) and matched. This tests the code, not the definitions: both versions were written by the same assistant.
- Row counts reconcile from 340,249 raw rows to 316,981 delivered orders.
- Dashboard night and day figures were compared with the SQL answers.
- I opened the live dashboard in a private window, filtered to Mumbai and the night band, and saw 8,973 orders and a margin of -9.41 rupees per order, matching the answer to question 7.

**Where AI was wrong.**

- Before seeing the data, it warned that store-nights with no orders would distort night margin if left out. In fact all 896 store-nights had at least one order. The rule is still implemented, but the concern did not apply here.
- Its first pipeline loaded rider cost as text, so the margin query failed. A second type mismatch broke the experiment script. Both were fixed by casting to numbers.


## Bonus
**Do night users order more by day?** No. Difference-in-differences on day orders per user (8 weeks before and after) is -0.05 (95% CI -0.11 to 0.01). Night users chose themselves, so this is not causal proof.

**4-week night forecast.** About 3,570 night orders a week across cities, assuming the current fee split. Method: last-4-week city level times a weekday factor. Daily error on a 14-day holdout: 3.2%. It does not model trend or festivals.

## M3. The 12 questions

### Q1 Delivered orders after cleaning (16 weeks)

| delivered_orders |
|---|
| 316981 |

```sql
SELECT count(*) AS delivered_orders FROM orders;
```

### Q2 Net GMV by city since launch

| city | gmv | refunds | net_gmv |
|---|---|---|---|
| Bengaluru | 32768928.7 | 645156.96 | 32123771.74 |
| Mumbai | 29750190.0 | 586162.51 | 29164027.49 |
| Gurugram | 17351666.92 | 334294.26 | 17017372.66 |
| Hyderabad | 17133019.82 | 317167.3 | 16815852.52 |

```sql
SELECT city, round(sum(gmv),2) AS gmv, round(sum(refunded_gmv),2) AS refunds,
       round(sum(gmv - refunded_gmv),2) AS net_gmv
FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
```

### Q3 Night share of orders since launch

| night_share_pct |
|---|
| 16.89 |

```sql
SELECT round(100.0 * avg(is_night::INT), 2) AS night_share_pct FROM orders WHERE since_launch;
```

### Q4 AOV night vs day since launch

| is_night | aov |
|---|---|
| True | 475.08 |
| False | 575.3 |

```sql
SELECT is_night, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;
```

### Q5 On-time % night vs day since launch

| is_night | on_time_pct |
|---|---|
| True | 80.31 |
| False | 66.58 |

```sql
SELECT is_night, round(100.0*avg(on_time::INT),2) AS on_time_pct
FROM orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;
```

### Q6 Contribution margin per order night vs day since launch

| is_night | orders | cm_per_order |
|---|---|---|
| True | 29343 | -21.52 |
| False | 144383 | 97.17 |

```sql
WITH o AS (
  SELECT is_night, count(*) AS n, sum(net_revenue - rider_cost - packaging_cost) AS cm
  FROM orders WHERE since_launch GROUP BY is_night),
s AS (SELECT sum(store_cost) AS store_cost FROM store_nights)
SELECT is_night, n AS orders,
       round((cm - CASE WHEN is_night THEN store_cost ELSE 0 END) / n, 2) AS cm_per_order
FROM o, s ORDER BY is_night DESC;
```

### Q7 Night contribution margin per order by city (most negative first)

| city | night_orders | cm_per_night_order |
|---|---|---|
| Hyderabad | 5061 | -52.14 |
| Gurugram | 5239 | -50.65 |
| Mumbai | 8973 | -9.41 |
| Bengaluru | 10070 | -1.77 |

```sql
WITH o AS (
  SELECT city, count(*) AS n, sum(net_revenue - rider_cost - packaging_cost) AS cm
  FROM orders WHERE since_launch AND is_night GROUP BY city),
s AS (SELECT city, sum(store_cost) AS store_cost FROM store_nights GROUP BY city)
SELECT city, n AS night_orders, round((cm - store_cost)/n, 2) AS cm_per_night_order
FROM o JOIN s USING (city) ORDER BY cm_per_night_order;
```

### Q8 Night repeat rate since launch

| night_customers | repeaters | repeat_rate_pct |
|---|---|---|
| 8968 | 7687 | 85.72 |

```sql
WITH c AS (SELECT customer_id, count(*) AS n FROM orders WHERE since_launch AND is_night GROUP BY 1)
SELECT count(*) AS night_customers, count(*) FILTER (n >= 2) AS repeaters,
       round(100.0 * count(*) FILTER (n >= 2) / count(*), 2) AS repeat_rate_pct FROM c;
```

### Q9 Refund rate night vs day since launch (refund attributed to the original order)

| is_night | refund_rate_pct |
|---|---|
| True | 2.719 |
| False | 1.81 |

```sql
SELECT is_night, round(100.0*sum(refunded_gmv)/sum(gmv), 3) AS refund_rate_pct
FROM orders WHERE since_launch GROUP BY is_night ORDER BY is_night DESC;
```

### Q10 Duplicate order rows removed

| duplicate_rows_removed |
|---|
| 3702 |

```sql
SELECT (SELECT count(*) FROM typed) - (SELECT count(*) FROM deduped) AS duplicate_rows_removed;
```

### Q11 Raw rows stamped in UTC

| utc_rows |
|---|
| 102224 |

```sql
SELECT count(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z';
```

### Q12 Night orders per assigned user since launch, by experiment group

| experiment_group | assigned | night_orders | night_orders_per_user | lift_pct |
|---|---|---|---|---|
| free_delivery | 21098 | 15754 | 0.7467 | 14.85 |
| control | 20902 | 13589 | 0.6501 | 0.0 |

```sql
WITH users AS (SELECT experiment_group, count(*) AS assigned FROM raw_experiment GROUP BY 1),
o AS (SELECT experiment_group, count(*) AS night_orders FROM orders
      WHERE since_launch AND is_night GROUP BY 1),
x AS (SELECT u.experiment_group, assigned, night_orders, night_orders*1.0/assigned AS per_user
      FROM users u JOIN o USING (experiment_group))
SELECT experiment_group, assigned, night_orders, round(per_user,4) AS night_orders_per_user,
       round(100*(per_user / max(per_user) FILTER (experiment_group='control') OVER () - 1), 2) AS lift_pct
FROM x ORDER BY experiment_group DESC;
```

