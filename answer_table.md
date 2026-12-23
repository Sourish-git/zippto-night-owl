# Zippto Night Owl: answer table
Queries run on the cleaned table `clean` (built in the notebook). Q6 and Q7 use the view `econ` and table `store_cost`.

## Q1. Delivered orders after cleaning
**Answer:** 316,981
```sql
SELECT count(*) AS delivered_orders FROM clean
```

## Q2. Net GMV by city since launch
**Answer:** Bengaluru 32,123,772; Mumbai 29,164,027; Gurugram 17,017,373; Hyderabad 16,815,853
```sql
SELECT city, round(sum(gmv),2) AS gmv, round(sum(refund_amt),2) AS refunds, round(sum(gmv-refund_amt),2) AS net_gmv
FROM clean WHERE since_launch GROUP BY city ORDER BY net_gmv DESC
```

## Q3. Night share of orders (%)
**Answer:** 16.89%
```sql
SELECT round(100.0*avg(is_night::INT),2) AS night_share_pct FROM clean WHERE since_launch
```

## Q4. AOV, night and day
**Answer:** night Rs 475.08, day Rs 575.3
```sql
SELECT is_night, round(avg(gmv),2) AS aov FROM clean WHERE since_launch GROUP BY is_night ORDER BY is_night DESC
```

## Q5. On-time %
**Answer:** night 80.31%, day 66.58%
```sql
SELECT is_night, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct
FROM clean WHERE since_launch GROUP BY is_night ORDER BY is_night DESC
```

## Q6. Contribution margin per order
**Answer:** night Rs -21.52, day Rs 97.17
```sql
WITH t AS (SELECT is_night, city, count(*) orders, sum(gmv) gmv, sum(discount) discount, sum(net_rev) net_rev,
   sum(rider) rider, sum(packaging) packaging, sum(refund_amt) refunds FROM econ WHERE since_launch GROUP BY ALL),
u AS (SELECT t.*, CASE WHEN is_night THEN s.night_store_cost ELSE 0 END AS store_cost FROM t JOIN store_cost s USING(city))
SELECT is_night, round(sum(net_rev-rider-packaging-store_cost)/sum(orders),2) AS margin_per_order
FROM u GROUP BY is_night ORDER BY is_night DESC
```

## Q7. City with the worst night margin
**Answer:** Hyderabad (Rs -52.14)
```sql
WITH t AS (SELECT is_night, city, count(*) orders, sum(gmv) gmv, sum(discount) discount, sum(net_rev) net_rev,
   sum(rider) rider, sum(packaging) packaging, sum(refund_amt) refunds FROM econ WHERE since_launch GROUP BY ALL),
u AS (SELECT t.*, CASE WHEN is_night THEN s.night_store_cost ELSE 0 END AS store_cost FROM t JOIN store_cost s USING(city))
SELECT city, round((net_rev-rider-packaging-store_cost)/orders,2) AS margin_per_night_order
FROM u WHERE is_night ORDER BY margin_per_night_order LIMIT 4
```

## Q8. Night repeat rate (%)
**Answer:** 85.72%
```sql
SELECT count(*) AS night_customers, count(*) FILTER (WHERE n>=2) AS repeaters,
 round(100.0*count(*) FILTER (WHERE n>=2)/count(*),2) AS repeat_rate_pct
FROM (SELECT customer_id, count(*) n FROM clean WHERE since_launch AND is_night GROUP BY customer_id)
```

## Q9. Refund rate (%)
**Answer:** night 2.719%, day 1.81%
```sql
SELECT is_night, round(100.0*sum(refund_amt)/sum(gmv),3) AS refund_rate_pct
FROM clean WHERE since_launch GROUP BY is_night ORDER BY is_night DESC
```

## Q10. Duplicate rows removed
**Answer:** 3,702
```sql
SELECT (SELECT count(*) FROM std) - (SELECT count(*) FROM dedup) AS duplicate_rows_removed
```

## Q11. Raw UTC rows
**Answer:** 102,224
```sql
SELECT count(*) AS raw_utc_rows FROM orders WHERE created_at LIKE '%Z'
```

## Q12. Night orders per assigned user
**Answer:** free 0.7467, control 0.6501, lift 14.85%
```sql
WITH users AS (SELECT experiment_group, count(*) n FROM experiment_assignment GROUP BY 1),
o AS (SELECT a.experiment_group, count(*) k FROM clean c JOIN experiment_assignment a USING(customer_id)
  WHERE c.is_night AND c.since_launch GROUP BY 1),
r AS (SELECT experiment_group, n, k, k*1.0/n AS per_user FROM users JOIN o USING(experiment_group))
SELECT *, round(100*(per_user/(SELECT per_user FROM r WHERE experiment_group='control')-1),2) AS lift_pct FROM r ORDER BY 1
```
