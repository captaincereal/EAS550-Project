# Analytical queries

The three queries are in [sql/analytical_queries.sql](../sql/analytical_queries.sql), in the order below. They read the dbt tables in `analytics_marts`.

Results use the Phase 1 sample: 10,000 orders and 11,192 item lines, from September 2016 to May 2017. Q1 and Q2 exclude canceled and unavailable orders. Other statuses stay included, so the totals measure item value ordered, not money collected. Freight is reported separately.

## Q1. Monthly merchandise value by category

Which three categories have the highest item value each month?

The first CTE groups item lines by month and category. It sums `price` and `freight_value` and counts distinct orders. Window functions then calculate each category's share of the month's item value and rank the categories. Only the top three are shown. The share uses all categories, not just the top three.

In March 2017, `informatica_acessorios` leads with BRL 28,145.60, or 7.6% of the month's item value. From January onward, the leading category's share ranges from 6.9% to 11.3%.

An order with items in two categories counts once in each category. Do not add category order counts to get a monthly order count.

## Q2. Top sellers by state

Which three sellers have the highest item value in each seller state?

A CTE sums item prices for each seller. Window functions calculate the seller's share of the state's total and assign a rank. Ties are broken by order count, then seller ID, so the top three stay consistent between runs.

The leading seller accounts for 86.3% of item value in ES, compared with 6.0% in SP. These shares describe this sample, not the full market. A state with only one seller in the sample has a share of 100% by default.

## Q3. On-time delivery by customer state

What percentage of delivered orders arrive on or before the estimated date?

The CTE groups item lines into one row per order before counting deliveries. Orders without a delivery date or estimate are excluded. Results show delivered orders, late orders, the on-time percentage, and average delivery days for each customer state.

Delivery on the estimated calendar day counts as on time. The fact's `is_late` flag compares timestamps instead. This query uses dates explicitly and does not change the dbt model.

Of 9,436 delivered orders, 406 are late, giving an overall on-time rate of 95.7%. The timestamp flag would count 485 as late. AP has a 75.0% on-time rate, but only eight delivered orders, so that result needs caution.

## Run the queries

Install the dependencies in `requirements.txt` and `dbt/requirements.txt`. Set the `DB_*` variables from the README for an empty local database. Load a fixture from the repository root:

```powershell
$env:FIXTURE_PATH = 'fixtures/small'
python src/load_fixture.py
```

From `dbt/`, run:

```text
dbt build --profiles-dir .
```

Then run this from the repository root in PowerShell. Enter the database password when prompted.

```powershell
psql -X -v ON_ERROR_STOP=1 `
  -h $env:DB_HOST -p $env:DB_PORT `
  -U $env:DB_USER -d $env:DB_NAME `
  -f sql/analytical_queries.sql
```

Use `fixtures/large` for the larger fixture. The full sample uses the README's ingestion steps instead. Use a separate database for each dataset.

## Checks and limits

- SQLFluff passes. All 10 models and 20 tests pass on both fixtures and the full sample. `dbt docs generate --profiles-dir .` also succeeds.
- All three queries run on each dataset. Results match separate calculations on the raw tables. Local versions were PostgreSQL 18.6, dbt-core 1.12.7, dbt-postgres 1.10.2, and SQLFluff 4.5.0.
- Q1 and Q2 return a null share when total item value is zero.
- Orders without item lines are absent from the fact and these results.
- The sample contains the earliest 10,000 orders. It does not represent the full dataset, and the final month is incomplete.
