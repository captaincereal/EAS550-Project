# Contributions

## Hanu Varma Pinamaraju (`captaincereal`)

My Phase 3 work is the Streamlit interface, charts, customer-state filter, result validation, caching, and Render startup configuration. The page is in `app/streamlit_app.py`, the cached loader is in `app/dashboard_data.py`, and the interface tests are in `tests/test_dashboard.py`.

I use monthly distinct-order counts for the order KPI because category counts can overlap. I reconcile merchandise totals separately. That checks consistency between the summaries, but I don't treat it as proof that every eligible source record was included. The same distinction matters for the cache timestamp: it tells me when results were fetched, not when the data changed.

I ran the earlier dashboard, checked that changing state changed the displayed results, and reviewed the Python code. I can explain the current code's behavior for cached results, empty results, malformed query output, and failures. Database integration and hosted deployment remain open.

## Matt Gensel

Matt's Phase 3 responsibilities are the PostgreSQL connection, parameterized queries, restricted app role, TLS, and database integration checks. The expected functions and result columns are in [the query interface](dashboard_contract.md).

## Integration

The interface and query interface were prepared on December 13, 2026. We still need to connect the app to Neon, verify deployment, interpret the database-backed application results, and record the video. Phase 3 issue, PR, and teammate-review links haven't been recorded in this copy yet.

The agreed Phase 2 responsibilities are retained in [PHASE_2.md](PHASE_2.md).
