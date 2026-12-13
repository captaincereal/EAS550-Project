# Deliberate dbt failures

[PR #9](https://github.com/jmgensel/EAS550-Project/pull/9), on `invalid-fixture-demo`, retains the Phase 2 failure examples. The final three demonstration commits are:

- [Delivery before purchase](https://github.com/jmgensel/EAS550-Project/commit/5f5ae977713b33f8134301d66c460cc98d8e238d)
- [Incorrect line total](https://github.com/jmgensel/EAS550-Project/commit/b61be58c5396d9ae412d41797664e4867cbce397)
- [Fact-row mismatch](https://github.com/jmgensel/EAS550-Project/commit/b1df80b3e56c0e311f9af2b70a843e0806f3d7de)

Open a commit's checks and follow the Database CI details to inspect the failure. In the current workflow the dbt step is named `Run dbt build`. The logs identify the failing test. A red workflow result alone doesn't establish that the intended data test failed, so inspect the actual dbt output.

These examples belong to the demonstration branch. Restore valid data and models before running the submission checks.
