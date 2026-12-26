-- Run from the folder holding the raw CSVs (DuckDB)
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('orders.csv.gz', header=true,
  types={'created_at':'VARCHAR','is_test':'VARCHAR'});
CREATE OR REPLACE TABLE stores AS SELECT * FROM 'stores.csv';
CREATE OR REPLACE TABLE assignment AS SELECT * FROM 'experiment_assignment.csv';
CREATE OR REPLACE TABLE rider AS SELECT * FROM 'cost_rider_by_hour.csv';

-- 1. UTC (legacy_pos) -> IST; 2. city spellings
CREATE OR REPLACE TABLE std AS
SELECT * EXCLUDE (city, created_at),
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city,
  CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)
    + CASE WHEN source_system='legacy_pos' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts
FROM raw;

-- 3. duplicates (prefer the app copy); 4. test orders
CREATE OR REPLACE TABLE dedup AS SELECT * FROM std
QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY source_system)=1;
CREATE OR REPLACE TABLE valid AS SELECT * FROM dedup WHERE lower(is_test)='false';

-- 5. delivered orders, with refunds joined to the ORIGINAL order
CREATE OR REPLACE TABLE orders_clean AS
WITH ref AS (SELECT replace(order_id,'-R','') AS order_id, -sum(gmv) AS refund
             FROM valid WHERE status='REFUNDED' GROUP BY 1)
SELECT v.*, coalesce(ref.refund,0) AS refund,
  hour(v.ts)<4 AS night, v.ts>=TIMESTAMP '2026-09-28' AS since_launch,
  0.22*(v.gmv-v.discount)+v.delivery_fee AS net_revenue,
  r.rider_cost_per_order AS rider_cost, 7.0 AS packaging
FROM valid v LEFT JOIN ref USING (order_id)
JOIN rider r ON r.hour=hour(v.ts)
WHERE v.status='DELIVERED';
