# Contributions

## Hanu Varma Pinamaraju (`captaincereal`)
NOTE: I, Matt, filled in Phase 1 and 2 in this section, using previous documentation and summarizing work, 
so that the contributions requirement would be definitely fulfilled (I wasn't sure if this file required work from all 3 phases and wanted to be safe.)
Hanu is aware of this and will make any edits he sees fit. The segment remains in first person for consistency.
### Phase 1
This phase did not have a clean assignment of work, we both picked up each other's slack and filled in where necessary.

I wrote several .py files (config, subset, validate, verify) and updated the SQL queries.

I also wrote the documentation in this phase.

### Phase 2
My assigned Phase 2 work was the sources, staging models, fact and dimensions, grain and join definitions, star diagram, dbt tests, analytical queries, and model documentation.

I authored the files in the dbt directory, creating and running the tests used in the dbt command. Afterwards, I wrote the documentation regarding the analytical queries authored here.

I also contributed to the general Phase 2 documentation and wrote the star schema for this phase.

### Phase 3
My Phase 3 work is the Streamlit interface, charts, customer-state filter, result validation, caching, and Render startup configuration. The page is in `app/streamlit_app.py`, the cached loader is in `app/dashboard_data.py`, and the interface tests are in `tests/test_dashboard.py`.

I use monthly distinct-order counts for the order KPI because category counts can overlap. I reconcile merchandise totals separately. That checks consistency between the summaries, but I don't treat it as proof that every eligible source record was included. The same distinction matters for the cache timestamp: it tells me when results were fetched, not when the data changed.

I ran the earlier dashboard, checked that changing state changed the displayed results, and reviewed the Python code. I can explain the current code's behavior for cached results, empty results, malformed query output, and failures. Database integration and hosted deployment remain open.

## Matt Gensel (`jmgensel`)
### Phase 1
This phase did not have a clean assignment of work, we both picked up each other's slack and filled in where necessary.

I started by creating the codebase skeleton, including the dataset, a first draft of the schema, and ingest.py.

After Hanu's contributions, I verified his work and updated the documentation.

### Phase 2
My assigned work was isolated PostgreSQL for CI, GitHub Actions, SQL linting, fixtures, passing and failing CI examples, and EXPLAIN comparisons.

I authored and implemented CI into the github repo workflow. Then, I handled SQL linting and wrote scripts to generate valid fixtures for testing.

After testing, I wrote documentation on the performance analysis, and later finalized documentation in accordance with Hanu's contributions for this phase.

### Phase 3
My Phase 3 responsibilities are the PostgreSQL connection, parameterized queries, restricted app role, TLS, and database integration checks.

I authored queries.py, handled Neon integration and its read-only role for the dashboard, finalized requirements and managed the Neon database in its entirety.

Also to note, although not a particularly large responsibility, I handled the live visuals and audio equalization for the team video we recorded together 
(although the contents of the video itself was a joint effort).

## Integration

The interface and query interface were prepared on December 13, 2026. We still need to connect the app to Neon, verify deployment, interpret the database-backed application results, and record the video. Phase 3 issue, PR, and teammate-review links haven't been recorded in this copy yet.

The agreed Phase 2 responsibilities are retained in [PHASE_2.md](PHASE_2.md).
