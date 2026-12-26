-- Q1
SELECT count(*) AS q1 FROM orders_clean;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS q2_net_gmv FROM orders_clean WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100*avg(night::INT),2) AS q3_night_pct FROM orders_clean WHERE since_launch;
-- Q4, Q5, Q9
SELECT night, round(avg(gmv),2) AS q4_aov,
  round(100*avg((delivered_minutes<=promised_minutes)::INT),2) AS q5_ontime,
  round(100*sum(refund)/sum(gmv),2) AS q9_refund_rate
FROM orders_clean WHERE since_launch GROUP BY 1 ORDER BY 1;
-- Q6: store cost = every night-enabled store x 56 nights (28 Sep - 22 Nov)
WITH t AS (SELECT night, count(*) n, sum(net_revenue-rider_cost-packaging) cm
           FROM orders_clean WHERE since_launch GROUP BY 1),
s AS (SELECT count(*)*56*2300.0 AS cost FROM stores WHERE night_enabled)
SELECT night, round((cm - CASE WHEN night THEN cost ELSE 0 END)/n,2) AS q6_cm_per_order FROM t, s ORDER BY 1;
-- Q7
WITH t AS (SELECT city, count(*) n, sum(net_revenue-rider_cost-packaging) cm
           FROM orders_clean WHERE since_launch AND night GROUP BY 1),
s AS (SELECT city, count(*)*56*2300.0 AS cost FROM stores WHERE night_enabled GROUP BY 1)
SELECT city, round((cm-cost)/n,2) AS q7_night_cm_per_order FROM t JOIN s USING (city) ORDER BY 2;
-- Q8
SELECT round(100*avg((n>=2)::INT),2) AS q8_repeat_pct FROM
 (SELECT customer_id, count(*) n FROM orders_clean WHERE since_launch AND night GROUP BY 1);
-- Q10, Q11
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup) AS q10_duplicates,
       (SELECT count(*) FROM raw WHERE source_system='legacy_pos') AS q11_utc_rows;
-- Q12: all assigned users, including those with no orders
WITH u AS (SELECT a.experiment_group g, a.customer_id, count(o.order_id) n
  FROM assignment a LEFT JOIN orders_clean o
    ON o.customer_id=a.customer_id AND o.night AND o.since_launch GROUP BY 1,2)
SELECT g, count(*) users, sum(n) night_orders, round(avg(n),4) AS q12_per_user FROM u GROUP BY 1;

-- M1 row counts
SELECT (SELECT count(*) FROM raw) raw_rows, (SELECT count(*) FROM dedup) after_dedup,
  (SELECT count(*) FROM valid) after_test_removal, (SELECT count(*) FROM orders_clean) delivered,
  (SELECT count(*) FROM valid WHERE status='REFUNDED') refunds,
  (SELECT count(*) FROM valid WHERE status='CANCELLED') cancelled,
  (SELECT count(*) FROM dedup)-(SELECT count(*) FROM valid) test_rows,
  (SELECT count(*) FROM raw WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')) city_fixed;
