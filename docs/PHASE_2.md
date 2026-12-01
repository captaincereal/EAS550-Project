# Phase 2 Requirements - Explanation of Where To Find Deliverables
## Analytical model
- Star schema diagram: [star_schema.png](star_schema.png), with [Mermaid source](star_schema.mmd).
- Grain, measures, join paths, and fanout prevention: [star_schema.md](star_schema.md).

## DBT Tests, Models, Source Declarations, etc.
- All dbt-related files are in /dbt
- 20 tests in total: 17 configured generic tests in [dbt/models/marts/_marts.yml](../dbt/models/marts/_marts.yml) and 3 singular SQL tests in [dbt/tests](../dbt/tests).
- Coverage includes key uniqueness, non-null keys, relationships to all four dimensions, accepted order statuses, delivery/price business rules, and a nonzero fact count matching source item lines.
- Marts and staging found in /dbt/models
- Source declarations: [dbt/models/staging/_sources.yml](../dbt/models/staging/_sources.yml).
- Model and column documentation: [staging YAML](../dbt/models/staging/_staging.yml) and [marts YAML](../dbt/models/marts/_marts.yml).
- Generate docs with `cd dbt` followed by `dbt docs generate --profiles-dir .` using the configured DB_* environment variables. Output is created in `dbt/target`, which is gitignored and must be generated locally.
- Failure examples found on github; see dbt_demo.md for more information

## Analytical SQL
- Three executable queries: [sql/analytical_queries.sql](../sql/analytical_queries.sql).
- Questions, measures, SQL techniques, sample results, and limitations: [analytical_queries.md](analytical_queries.md).
- Q1: monthly product-category merchandise value, top-three ranking, and share of month.
- Q2: top three sellers per state, ranked by merchandise value, with each seller's state share.
- Q3: on-time delivery rate by customer state, counted once per delivered order using calendar dates.
- Together the queries use dimension joins, aggregation, CTEs, and window functions. Run instructions are in the write-up.

## CI
- Workflow defined in /.github/workflows
  - Contains working triggers, SQL linting, loading small fixture and running dbt build.
- Fully set up for automation on new commits & PRs into main on github; see Actions tab
- Fixture used for automated CI found in /fixtures/small
  - An additional, larger fixture used for performance testing found in /fixtures/large
- Tests pass on the most recent commit

## Performance
- Results of performance testing in /docs/performance_evaluation.md
- Fixture used for performance testing found in /fixtures/large
