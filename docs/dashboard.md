# Dashboard

My part is the Streamlit interface and deployment setup. I keep the page in `app/streamlit_app.py` and the loading function in `app/dashboard_data.py`. The interface expects Matt's query functions to supply monthly and category results for the same customer-state selection.

## Getting the order count right

The order KPI is the calculation I need to be able to defend. The fact table has one row per item. Counting those rows would give me an item count, even if I put an Orders label above it.

I use the monthly distinct-order counts instead. Each order has one purchase month, so those counts can be added across months. Categories work differently. If an order contains a book and a household product, it appears in both category counts. Adding those counts would count that order twice. That's why the bar chart's category counts don't feed the order KPI.

There is another limit to that number. Orders without item lines don't enter the fact table. The Phase 1 sample has 153 of them, so I label the KPI Orders with items. I wouldn't compare it with every source-table order and assume a lower total means the dashboard is broken.

I also keep the money label specific. The dashboard sums item prices and excludes freight, canceled orders, and unavailable orders. It isn't payment revenue or profit. The first and last month may be incomplete, and the chronological sample doesn't establish a trend for the whole Olist business.

## Following a state through the page

I turn All states into Python `None`. A selection such as SP stays a string. Changing the dropdown reruns the page, which calls `load_dashboard_data(state)` and unpacks three values: the monthly table, the category table, and their fetch time.

The helper imports Matt's two functions, passes the same state to both, and copies their results before preparing them. It normalizes first-of-month timestamps to midnight so their time of day can't drop a row during plotting. It checks the required columns, month and category keys, numeric values, and whole-number order counts. Zero item value is allowed. A fractional order count isn't.

I compare the two merchandise totals after rounding them to two decimal places. A one-cent mismatch fails that check. But agreement only tells me the summaries are consistent with each other. Both queries could omit the same orders and still agree. A wrong query could also return whole-number item counts under an orders column. My frontend checks can't establish that the SQL counted distinct orders correctly.

The page fills missing months with zero only inside the returned date range. That changes the plotting table, not PostgreSQL, and it doesn't prove the raw source has no orders in that month. The line chart uses that table. The bar chart takes the first 10 categories after sorting by item value. The KPI and expandable table still use all categories.

## Caching and failure behavior

I cache each pair of query results for 300 seconds, with separate entries for each state and All states. Returning to SP can reuse its earlier results. The page reruns, but the queries don't have to run again.

Five minutes isn't an automatic refresh schedule. An idle page stays as it is. The next request after expiry fetches both results again. The UTC caption keeps the original fetch time on a cache hit. Even a recent fetch doesn't mean the underlying dataset was recently updated.

I keep an empty selection separate from a failed load. If both valid tables are empty, the page says there are no matching orders. If only one is empty, or an empty table is missing required columns, loading fails and the page shows the unavailable message. It stops before displaying metrics or charts. It doesn't fall back to expired results if a new query fails.

I show a generic error because a connection failure can include credentials. Matt's backend logs need the same care.

## Checks

I ran the earlier dashboard, changed the state filter, and reviewed the Python code. I can explain the current flow through the page, cache, and validation checks. The [automated test output](../evidence/ui-tests.txt) records the checks of the current implementation, including chart data changing with the state, cache reuse, empty results, zero values, fractional counts, and the one-cent comparison.

The screenshot uses the large repository fixture. All states produced BRL 101,775.61 and 740 orders. SP produced BRL 40,578.72 and 307 orders. AC had no matching orders.

![Dashboard charts using the large fixture](../evidence/dashboard-preview.jpg)

The fixture checks cover the interface. Live application queries, parameter binding, role permissions, and TLS still need integration checks with Matt's code. If data changes between the two queries, their results may describe different points in time.

## Deployment and the remaining work

For Render Free, `render.yaml` installs `requirements.txt` and starts Streamlit on `0.0.0.0` using `$PORT`. It selects Python 3.13.13. `APP_DATABASE_URL` is the private connection setting Matt's layer should read. The variable name itself doesn't make the role read-only.

The health path, `/_stcore/health`, checks the Streamlit process. I still need to open the hosted app and check its database results. [Render Free](https://render.com/docs/free) can sleep after 15 idle minutes and take about a minute to wake. I won't use keep-alive pings, and durable data stays in Neon.

Matt's module is still pending. After integration, we need to compare the displayed aggregates with independent source-table SQL, verify the app role and TLS, and test the hosted filter and cold start. The final screenshots, application findings, team video, review links, and tagged submission commit follow those checks.
