# Analytical queries

Three queries over the star schema, saved together in [`sql/analytical_queries.sql`](../sql/analytical_queries.sql), in Q1, Q2, Q3 order. They read only the `analytics_marts` tables, so run `dbt build` first. Run all three with:

```bash
psql -X -v ON_ERROR_STOP=1 -h "$DB_HOST" -p "${DB_PORT:-5432}" -U "$DB_USER" -d "$DB_NAME" -f sql/analytical_queries.sql
```

The figures below come from the full Phase 1 sample (10,000 orders, 11,192 item lines, September 2016 to May 2017). On the CI fixtures the same queries run and return only a few rows. Set `PGPASSWORD` or use a password prompt for the command above. This example uses Bash environment variable syntax.

Two rules apply to everything here. Q1 and Q2 exclude canceled and unavailable orders; other statuses remain included, so their values measure orders placed rather than settled revenue. And the fact has one row per item line, so anything counted per order uses `count(distinct order_id)` or collapses lines first.

## Q1. Monthly revenue by product category

First statement in [`analytical_queries.sql`](../sql/analytical_queries.sql).

**Question.** Which product categories bring in the most each month, and how large a slice of that month is each one?

**Measures.** `merchandise_value` is `sum(price)` and `freight_value` is `sum(freight_value)`. They are reported separately to distinguish item prices from freight charged to the buyer. `orders` counts distinct orders within the category; an order spanning categories can appear in more than one category, so do not sum this column across categories. `pct_of_month` is the category's merchandise value divided by all merchandise value that month, and only the top three categories per month are shown.

**Technique.** A CTE aggregates by month and category, a second CTE adds a window `sum` for the share and a `row_number` for the rank, and the outer query keeps rank 3 and below.

**Reading it.** No category dominates. From January 2017 on, the leader holds 6.9 to 11.3 percent of the month, and the lead changes hands between `moveis_decoracao`, `beleza_saude`, `informatica_acessorios` and `cama_mesa_banho`. March 2017 is the largest category-month shown, at 28,145.60 BRL of `informatica_acessorios` (7.6 percent). The percentages for September and December 2016 look huge because those months hold only one or two orders. November 2016 has no row at all, because the sample has no orders included by Q1's status filter that month.

## Q2. Top sellers in each state

Second statement in [`analytical_queries.sql`](../sql/analytical_queries.sql).

**Question.** Who are the three biggest sellers in each seller state, and how concentrated is each state?

**Ranking metric.** Merchandise value, `sum(price)`, excluding canceled and unavailable orders. Ties are broken by more distinct orders first and then by `seller_id`. That makes `row_number` hand out one distinct rank per seller, so the result is identical on every run. This isn't hypothetical, the sample contains sellers with equal totals in the same state.

**Technique.** A CTE totals each seller, then `row_number` and a window `sum` rank sellers within their state and compute `pct_of_state`.

**Reading it.** Concentration varies a lot. In ES one seller holds 86.3 percent of the state's value, and in RJ the leader holds 44.9 percent (184 orders). SP is the opposite, with the top seller at only 6.0 percent of a much larger pool, so it is a crowded market. A state with only one represented seller shows 100 percent, which says little about performance. Rank 1 in MG has fewer orders than rank 2 but more value, so value and order count don't always agree.

## Q3. On-time delivery by customer state

Third statement in [`analytical_queries.sql`](../sql/analytical_queries.sql).

**Question.** In each customer state, what share of delivered orders arrive on or before the estimated date?

**Measures.** `delivered_orders` is the denominator. `late_orders` counts orders delivered after `estimated_delivery_at`. `on_time_pct` is the share not late. `avg_delivery_days` averages whole days from purchase to delivery.

**Technique.** A CTE collapses the item lines to one row per order and state, using `bool_or(delivered_at::date > estimated_delivery_at::date)` and `max(delivery_days)`. Without that step a five-item order would count five times. Orders without a delivery timestamp or estimated delivery timestamp are filtered out before counting, so they never enter the denominator.

**Reading it.** Across all states 9,436 orders were delivered and 406 were late, about 95.7 percent on time. Both numbers match a direct count on the raw `orders` and `order_items` tables. DF is at 98.7 percent and MG at 98.3 percent. Several northeastern states trail, among them CE at 87.2 percent, BA at 92.3 percent, and AL at 79.0 percent with 62 orders. They also show longer average delivery times, 22 to 28 days against about 11 in SP. AP shows the lowest rate at 75.0 percent, but that is 2 late orders out of 8, so it isn't a reliable figure.

## Limits

- Orders with no item lines aren't in the fact, so they appear in none of these results.
- The sample is the 10,000 earliest orders, so these are patterns for late 2016 to mid 2017, not for the full dataset.
- Q3 compares calendar dates explicitly. The estimate is a date with a midnight time, so an order delivered on the estimated day, at any hour, counts as on time. The existing fact's `is_late` flag compares raw timestamps and would flag 485 orders as late instead of 406; Q3 deliberately does not use that flag.
- Q1 and Q2 report a null percentage when the corresponding monthly or state merchandise total is zero, avoiding division by zero.

## Validation

Validated on December 1, 2026 using isolated local PostgreSQL 18.6, dbt-core 1.12.7, dbt-postgres 1.10.2, and SQLFluff 4.5.0:

- `sqlfluff lint sql/ --dialect postgres` passes.
- `dbt build --profiles-dir .` from `dbt/` passes all 10 models and 20 tests on `fixtures/small`, `fixtures/large`, and the full Phase 1 sample: `PASS=30 WARN=0 ERROR=0` for each.
- All three queries execute on each dataset. Q1/Q2/Q3 return 10/4/7 rows on the small fixture, 62/31/23 on the large fixture, and 21/45/27 on the full sample.
- Every result is reconciled against independent calculations over the raw Phase 1 tables. In particular, Q3's 9,436 delivered orders and 406 late orders match an order-level source count without joining item lines into the count.
- Zero-merchandise-total checks return null shares without division errors. Test changes were rolled back.
- `dbt docs generate --profiles-dir .` succeeds on the sample database and produces its catalog.

To reproduce with a new, empty local database, set the `DB_*` variables documented in the repository and `FIXTURE_PATH=fixtures/small` or `fixtures/large`, run `python src/load_fixture.py`, then run `dbt build --profiles-dir .` from `dbt/`. Run the SQL command at the top of this page from the repository root. For the full sample, use the README's schema and ingestion steps instead of the fixture loader. Each dataset needs its own empty database. The existing CI uses PostgreSQL 16 for the small fixture.
