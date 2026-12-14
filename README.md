# Olist commerce analytics

This EAS 550 project loads Olist order data into PostgreSQL, builds analytical models with dbt, and presents monthly item value and product-category totals in Streamlit. Both dashboard charts use a customer-state filter.

The repository includes the Phase 1 ingestion and verification code, Phase 2 models and SQL, and the Phase 3 interface. Matt's application query module and restricted Neon connection aren't included yet. There isn't a hosted application URL yet.

## Rubric requirements
| Requirement             | Where To Find                                                                                      |
|:------------------------|:---------------------------------------------------------------------------------------------------|
| Application value...    | Found on dashboard; specific analytical questions listed towards bottom of README.                 |
| Database integration... | Proven by working dashboard and use of environment variables instead of hardcoded connection info. |
| Deployment...           | See section "Dashboard and Tests" for instructions to launch the dashboard.                        |
| Reproducibility         | The instructions you're about to read through this README!                                         |

## Data and design

The input is the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), published under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The five CSVs in `data/` are included for local reproduction. Their versions, row counts, and checksums are recorded in [the source manifest](docs/source_manifest.json), with [the local input check](evidence/source-checks.json) confirming this copy. Raw data stays excluded from new Git additions.

The loader selects the earliest 10,000 orders by purchase time, with `order_id` breaking ties. It retains their item lines and referenced customers, products, and sellers. The source tables are in `public`. dbt builds `analytics_staging` views and `analytics_marts` tables.

- [Source ERD](docs/erd.md) and [relational design](docs/design_note.md)
- [Star schema](docs/star_schema.md) and [application architecture](docs/architecture.md)
- [Analytical queries and findings](docs/analytical_queries.md), [performance note](docs/performance_evaluation.md), and [Phase 2 evidence](docs/PHASE_2.md)
- [Dashboard behavior, checks, and deployment](docs/dashboard.md) and [query interface](docs/dashboard_contract.md)
- [Contributions](docs/contributions.md) and [disclosure](docs/AI_USAGE.md)

## Install

Use Python 3.13.13 and PostgreSQL with its client tools available on PATH. From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
```

On macOS or Linux, use `.venv/bin/python` and `.venv/bin/dbt` in place of the Windows executable paths. `requirements-dev.txt` installs dbt, SQLFluff, and the psycopg2 driver used by the fixture loader. The full CSV loader uses the psycopg 3 driver in `requirements.txt`.

## Build the database

Create an empty project database first. Configure the loading role in your terminal. It needs permission to create and populate the source and analytical objects.

```powershell
$env:DATABASE_URL = '' # Use the DB_* settings below instead of an existing URL.
$env:DB_HOST = '127.0.0.1'
$env:DB_PORT = '5432'
$env:DB_NAME = 'olist_local'
$env:DB_USER = 'your_postgres_user'
$env:DB_PASSWORD = Read-Host 'Database password' -MaskInput
$env:PGPASSWORD = $env:DB_PASSWORD

psql -X -v ON_ERROR_STOP=1 -h $env:DB_HOST -p $env:DB_PORT -U $env:DB_USER -d $env:DB_NAME -f sql/schema.sql
.\.venv\Scripts\python.exe -m src.verify --replay --data-dir data --output evidence/reproduced.json
```

The replay loads the data twice and compares counts, keys, relationships, monetary totals, and row fingerprints. Each load refreshes the five tables in one transaction. Run it in a dedicated project database.

The saved [Phase 1 evidence](evidence/phase1.json) records 10,000 orders, 10,000 customer records, 11,192 item lines, 5,253 products, and 890 sellers. Item prices total BRL 1,420,857.13 and freight totals BRL 216,858.65. There are 153 orders without item lines. The sample runs from September 4, 2016 through May 17, 2017.

Build and document the analytical models, then run the SQL:

```powershell
.\.venv\Scripts\dbt.exe build --project-dir dbt --profiles-dir dbt
.\.venv\Scripts\dbt.exe docs generate --project-dir dbt --profiles-dir dbt
psql -X -v ON_ERROR_STOP=1 -h $env:DB_HOST -p $env:DB_PORT -U $env:DB_USER -d $env:DB_NAME -f sql/analytical_queries.sql
```

For a smaller database, use `fixtures/small` or `fixtures/large` with `src/load_fixture.py` instead of the schema and full-load commands. That script creates the schema itself. Use a separate empty database for each fixture.

```powershell
$env:FIXTURE_PATH = 'fixtures/small'
.\.venv\Scripts\python.exe src/load_fixture.py
```

To load the full dataset on Neon, run
```powershell
python src/load_full.py
```

## Dashboard and tests

You can find the live dashboard at https://olist-sales-explorer.onrender.com/

The dashboard expects functions in `app/queries.py`, as specified in [the query interface](docs/dashboard_contract.md). After those functions and the read-only app connection are configured:

First, update environment variables to use the Neon database:
```powershell
$env:APP_DATABASE_URL="postgresql://dashboard_reader:npg_VF9LSz5rGEMN@ep-cold-butterfly-beatcqc7-pooler.c-9.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
$env:DB_HOST="ep-cold-butterfly-beatcqc7-pooler.c-9.us-east-2.aws.neon.tech"
$env:DB_PORT="5432"
$env:DB_USER="dashboard_reader"
$env:DB_PASSWORD="npg_VF9LSz5rGEMN"
$env:DB_NAME="neondb"
```

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

Run the interface tests separately:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The interface tests use controlled query results. They don't verify PostgreSQL or deployment. The [local review record](evidence/final-review.json) separately records a full ingestion replay, dbt builds on both fixtures and the full sample, SQL linting, and analytical SQL execution in isolated PostgreSQL. [The replay output](evidence/review-replay.json), [query results](evidence/analytical-results.json), and [raw performance plans](evidence/performance-review.json) retain the evidence.

Database CI loads a small fixture into isolated PostgreSQL and runs SQLFluff and dbt. Dashboard UI checks the interface. New changes still need a passing GitHub run for the submitted commit.

## Interpreting the dashboard

Item value means the sum of item prices in BRL, excluding freight, canceled orders, and unavailable orders. Other statuses remain, so it isn't payment revenue or profit. An order can contain several categories. Its category order counts overlap, while its monthly count should appear once.

Orders without item lines don't enter the fact table. The sample is chronological, and the last month is incomplete. A higher monthly total doesn't establish growth across the full Olist business.

The remaining Phase 3 work is database integration, Render deployment, database-backed screenshots, two supported application findings, the team video, review links, and a final tagged commit. See [the dashboard notes](docs/dashboard.md) for the checks and startup configuration.

Analytical Questions answered by the dashboard:
- How does merchandise value change over time, and how does it vary by customer state?
- Which product categories contribute the most merchandise value?
