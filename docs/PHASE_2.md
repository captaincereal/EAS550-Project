# Phase 2 models, tests, and evidence

The dbt project contains five staging views, one item-line fact table, and four dimensions. [The star schema](star_schema.md) explains the grain, measures, and join paths. Its [diagram](star_schema.png) has an editable [Mermaid source](star_schema.mmd).

## Build and tests

Install the root and development requirements as described in the README. From the repository root:

```powershell
.\.venv\Scripts\dbt.exe build --project-dir dbt --profiles-dir dbt
.\.venv\Scripts\dbt.exe docs generate --project-dir dbt --profiles-dir dbt
```

The 20 configured tests consist of 17 generic tests in `dbt/models/marts/_marts.yml` and three standalone SQL tests in `dbt/tests/`. Source declarations are in `dbt/models/staging/_sources.yml`. Model and column descriptions are in the staging and marts YAML files.

[The deliberate-failure examples](dbt_demo.md) link to the separate invalid-fixture branch. Keep those invalid changes out of the submission branch.

## SQL and performance

[The three analytical queries](../sql/analytical_queries.sql) have [measure definitions and findings](analytical_queries.md). [The performance note](performance_evaluation.md) retains the Phase 2 timing comparison and its limitations. The larger fixture and its generator are in `fixtures/large` and `src/create_performance_fixture.py`.

## Continuous integration

[Database CI](../.github/workflows/ci.yml) runs SQLFluff, loads `fixtures/small` into an isolated PostgreSQL service, and runs dbt build. It triggers on pull requests to main and pushes to main. Its connection settings target the CI service, not Neon.

[This passing run](https://github.com/jmgensel/EAS550-Project/actions/runs/46792580369) belongs to commit `5e75daea7d922b870b470b5b377227af6fd8a4a3`. It records the earlier repository baseline. It doesn't cover later local changes, which need their own passing GitHub run before submission.

The [December 13 local review](../evidence/final-review.json) records successful builds of all 10 models and all 20 tests on each of the small fixture, large fixture, and full sample. It also records SQL linting, analytical SQL, and docs generation. This is local evidence, not a new GitHub Actions run.

## Agreed responsibilities

My assigned Phase 2 work was the sources, staging models, fact and dimensions, grain and join definitions, star diagram, dbt tests, analytical queries, and model documentation.

Matt's assigned work was isolated PostgreSQL for CI, GitHub Actions, SQL linting, fixtures, passing and failing CI examples, and EXPLAIN comparisons.
