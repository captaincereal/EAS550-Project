# Performance Evaluation
## Baseline
Using the large fixtures (containing 750 orders from 750 customers, which contained 850 order items), I ran the following query three times:
```azure
EXPLAIN (ANALYZE, BUFFERS)
SELECT
    o.order_id,
    o.order_status,
    c.customer_state,
    oi.product_id,
    oi.price,
    oi.freight_value
FROM orders o
JOIN customers c
    ON o.customer_id = c.customer_id
JOIN order_items oi
    ON o.order_id = oi.order_id;
```
The average plan time for this query was 0.322 ms, and the average execution time was 0.570 ms, giving a good baseline for performance.

## Index Evaluation
Next, I ran a similar query to determine the database's index optimization:
```azure
EXPLAIN (ANALYZE, BUFFERS)
SELECT
    o.order_id,
    o.order_status,
    c.customer_state,
    oi.product_id,
    oi.price,
    oi.freight_value
FROM orders o
JOIN customers c
    ON o.customer_id = c.customer_id
JOIN order_items oi
    ON o.order_id = oi.order_id
WHERE c.customer_state = 'SP';
```
This gave an average of 1.742 ms execution time.
After creating the following index, I repeated the experiment:
```azure
CREATE INDEX idx_customers_state
ON customers (customer_state);
```
This gave an average of 0.564 ms execution time.
However, reviewing PostgreSQL's query plan, it was apparent that it decided to not use the new index and just perform a sequential scan as before. The speedup is therefore *likely* due to repeated queries completing faster, as was evident by the very slow first query execution before indexing. The most likely reason that the additional index was not used was simply due to the relatively small size of the database.

## CTE Rewrite Performance Evaluation
I ran the following query for a baseline:
```azure
SELECT
    o.order_id,
    o.order_status,
    c.customer_state,
    oi.product_id,
    oi.price,
    oi.freight_value
FROM orders o
JOIN customers c
    ON o.customer_id = c.customer_id
JOIN order_items oi
    ON o.order_id = oi.order_id
WHERE c.customer_state = 'SP'
ORDER BY o.order_id, oi.product_id;
```
This returned 351 rows. Next, I ran this EXPLAIN query:
```azure
EXPLAIN (ANALYZE, BUFFERS)
WITH filtered_customers AS (
    SELECT
        customer_id,
        customer_state
    FROM customers
    WHERE customer_state = 'SP'
)
SELECT
    o.order_id,
    o.order_status,
    c.customer_state,
    oi.product_id,
    oi.price,
    oi.freight_value
FROM orders o
JOIN filtered_customers c
    ON o.customer_id = c.customer_id
JOIN order_items oi
    ON o.order_id = oi.order_id;
```
After running this query three times, its average planning time was 0.350 ms and its average execution time was 0.447 ms. Over the three attempts, planning got slightly slower while execution got significantly faster.
Then, I re-ran the original query and the following CTE query:
```azure
WITH filtered_customers AS (
    SELECT
        customer_id,
        customer_state
    FROM customers
    WHERE customer_state = 'SP'
)
SELECT
    o.order_id,
    o.order_status,
    c.customer_state,
    oi.product_id,
    oi.price,
    oi.freight_value
FROM orders o
JOIN filtered_customers c
    ON o.customer_id = c.customer_id
JOIN order_items oi
    ON o.order_id = oi.order_id
ORDER BY o.order_id, oi.product_id;
```
The original query returned 351 rows, the same as before, and the CTE query returned the same result. The query plan indicated that the CTE was in fact optimized into the query, as there was no separate CTE scan. So, there is no evidence that the CTE significantly improved efficiency. However, we also can't assume that it does not improve efficiency due to the relatively small size of the fixture, so CTE analysis remains uncertain. 