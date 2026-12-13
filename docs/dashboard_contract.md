# Dashboard query interface

Matt's database layer supplies these functions in `app.queries`:

```python
get_monthly_revenue(customer_state: str | None) -> pandas.DataFrame
get_category_revenue(customer_state: str | None) -> pandas.DataFrame
```

`None` means all customer states. Otherwise, the argument is one uppercase Brazilian state code such as `SP`. The dropdown uses a fixed list of the 27 codes, including DF. A valid code with no matching orders returns empty DataFrames with the required columns.

Both functions must apply the same status and customer-state filters. Exclude `canceled` and `unavailable`. Keep the other statuses, matching the Phase 2 item-value definition. Use `analytics_marts.fct_order_items`, join customers through `customer_id`, and join products through `product_id`. The customer state isn't a column on the fact. Each dimension join must be many-to-one.

## Monthly result

| Column | Type | Meaning |
| --- | --- | --- |
| `month` | date, datetime, or ISO date string | First day of the purchase month, one row per month with matching orders |
| `merchandise_value` | Decimal or finite numeric | `SUM(price)` in BRL, excluding freight |
| `orders` | nonnegative integer | `COUNT(DISTINCT order_id)` within that month |

Group by purchase month across all eligible item lines. Return all months with matching orders. Don't restrict the result to the Phase 2 top-three categories. The loader normalizes datetime values to midnight while retaining the first-of-month date, then rejects duplicate months. The UI inserts zero-value months between the first and last returned months for the line chart.

## Category result

| Column | Type | Meaning |
| --- | --- | --- |
| `product_category` | non-null string | Product category from `dim_products`, with `unknown` for missing categories |
| `merchandise_value` | Decimal or finite numeric | `SUM(price)` in BRL for the category |
| `orders` | nonnegative integer | `COUNT(DISTINCT order_id)` within the category |

Return every category, with one row per category. The UI shows the top 10 in the bar chart and all categories in the data table. Monthly and category merchandise totals must agree to the cent. Category order counts can overlap. The KPI uses the sum of monthly distinct orders because an order has one purchase month.

Extra columns are ignored. Missing columns, duplicate group keys, invalid numeric values, inconsistent empty results, or different merchandise totals produce a safe unavailable message instead of misleading charts. Negative amounts aren't supported by this project's source-data rules.

## Connection and security

- Read the dedicated app connection from `APP_DATABASE_URL`. This is the secret expected by `render.yaml`. Don't reuse the loading account's `DATABASE_URL` or `DB_*` credentials.
- Require TLS for Neon. Use the psycopg SQLAlchemy driver already listed in `requirements.txt`.
- Bind the state parameter through SQLAlchemy or the database driver. Validate it again in the query layer.
- Grant the dashboard role only the database connection, schema usage, and SELECT privileges required for these queries. Verify its effective permissions, including inherited or PUBLIC privileges.
- Close connections after each operation, use a modest pool, and set bounded connection and query timeouts.
- Don't load CSVs or run ingestion or dbt during app startup.

The frontend replaces backend exceptions with a generic message and doesn't print their details. Backend code must also avoid logging connection strings or other secrets. The five-minute result cache sits around both query calls, so the query layer doesn't need a second data cache.

## Integration acceptance

1. Run the two functions with `None`, `SP`, and a valid state with no matching data, if one exists in the database.
2. Compare each aggregate with independent SQL on the source tables using the same status filter. Confirm monthly distinct orders aren't item-line counts.
3. Confirm the monthly and category merchandise totals agree for each state. Verify the state changes SQL results, rather than filtering a preloaded full result in Python.
4. Run the production Streamlit entry point with the read-only connection. Confirm both charts and the KPIs update.
5. Use an isolated database to verify that the app role can read the required analytical objects and can't write or read unrelated objects. Keep the results as evidence without credentials.

The query module and database integration checks are still open.
