# Project architecture

```mermaid
flowchart LR
    CSV[Olist source CSVs] --> ING[Python ingestion]
    ING --> RAW[PostgreSQL public schema\norders, items, customers, products, sellers]
    RAW --> DBT[dbt staging views and analytical models]
    DBT --> MARTS[Neon analytics_marts\nitem fact and dimensions]
    BROWSER[Evaluator's browser] --> UI[Streamlit on Render Free]
    UI --> CACHE[Five-minute cache by customer state]
    CACHE --> QUERY[Python parameterized query functions]
    QUERY -->|TLS and restricted read role| MARTS
    CI[GitHub Actions] --> TESTDB[Isolated PostgreSQL fixture and dbt tests]
    CI --> UITEST[Streamlit UI tests with substituted results]
```

Ingestion and dbt run outside the application. The app reads aggregate results from analytical objects and never rebuilds models on startup. The fact grain is one order item. Product and customer joins are many-to-one.

The diagram shows the intended hosted path. The interface and deployment configuration are present. Matt's query layer, the Neon app-role checks, and the hosted service are still open.

See [source ERD](erd.md), [star schema](star_schema.md), and [query interface](dashboard_contract.md).
