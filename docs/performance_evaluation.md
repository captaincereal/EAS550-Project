# Performance comparison

The December 13 recheck uses the saved `fixtures/large` data on PostgreSQL 18.6. It contains 750 orders, 750 customer records, and 850 item lines. The SP selection contains 313 orders and produces 351 joined item rows.

The [original Phase 2 note](https://github.com/jmgensel/EAS550-Project/blob/5e75daea7d922b870b470b5b377227af6fd8a4a3/docs/performance_evaluation.md) reported 313 result rows for this item-line query. That figure doesn't reproduce against the saved fixture. The comparison below uses the new measurements and links the actual output in [performance-review.json](../evidence/performance-review.json).

## Query and index

```sql
SELECT
    o.order_id,
    o.order_status,
    c.customer_state,
    oi.product_id,
    oi.price,
    oi.freight_value
FROM public.orders AS o
JOIN public.customers AS c ON o.customer_id = c.customer_id
JOIN public.order_items AS oi ON o.order_id = oi.order_id
WHERE c.customer_state = 'SP';
```

The tested index targets the customer-state restriction:

```sql
CREATE INDEX idx_review_customers_state
ON public.customers (customer_state);
```

The same query ran before and after adding the index. `ANALYZE` ran before measurement and again on customers after index creation. Both versions used the same local database and connection. The tables had already been accessed by dbt and the analytical queries, so these are warm-cache measurements.

## Timings and equal results

All times are milliseconds. Each cell shows planning time followed by execution time.

| Version | Run 1 | Run 2 | Run 3 | Median planning | Median execution |
| --- | --- | --- | --- | ---: | ---: |
| Before index | 0.605 / 0.880 | 0.387 / 1.037 | 0.367 / 0.892 | 0.387 | 0.892 |
| After index | 0.661 / 1.009 | 0.349 / 0.793 | 0.324 / 0.758 | 0.349 | 0.793 |

Each version returned 351 rows. The complete results were sorted and fingerprinted, and both fingerprints matched. Equal row counts alone weren't used as the equality check.

The small difference in median execution time doesn't establish an indexing benefit. Both versions used the same plan shape, and ordinary cache and timing variation remain plausible explanations.

## Plan interpretation

The saved plans include every `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` result from the six runs.

- The root hash join estimated 355 rows and returned 351.
- The customer scan estimated and returned 313 SP customer records. Joining those to orders produced 313 orders.
- Joining to 850 item lines produced 351 result rows because an order can contain several items.
- Both versions used sequential scans and hash joins. The new state index wasn't selected.

SP matches about 42% of the customer table, and the fixture has only 750 customer rows. A sequential scan is a reasonable plan for this data. Creating an index doesn't require PostgreSQL to use it.

## Table sizes

These values come from `pg_total_relation_size` before the extra index. They include the table and its existing indexes and associated storage.

| Table | Rows | Bytes |
| --- | ---: | ---: |
| customers | 750 | 204,800 |
| orders | 750 | 311,296 |
| order_items | 850 | 245,760 |
| products | 718 | 172,032 |
| sellers | 417 | 122,880 |

After creating the state index, total customer-table storage was 221,184 bytes.

## Limits

This check supports an equal-results comparison and explains the plan for the saved fixture. Three warm-cache runs on a small local database don't establish a general speedup or predict Render and Neon performance. The older CTE timings aren't reused as new measurements. The new comparison tests the state index only.
