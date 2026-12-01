# Phase 2 Requirements - Explanation of Where To Find Deliverables
## Analytical model
- Star schema found in /docs

## DBT Tests, Models, Source Declarations, etc.
- All dbt-related files are in /dbt
- Tests in /dbt/tests
- Marts and staging found in /dbt/models
- DBT doc generate output found in /dbt/target
- Failure examples found on github; see dbt_demo.md for more information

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