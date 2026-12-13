import os
from functools import lru_cache

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text, bindparam, String
from sqlalchemy.engine import make_url


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

load_dotenv()

STATES = frozenset(
    """
    AC AL AP AM BA CE DF ES GO MA MT MS MG
    PA PB PR PE PI RJ RN RS RO RR SC SP SE TO
    """.split()
)

MONTHLY_COLUMNS = [
    "month",
    "merchandise_value",
    "orders",
]

CATEGORY_COLUMNS = [
    "product_category",
    "merchandise_value",
    "orders",
]


# --------------------------------------------------
# DATABASE ENGINE
# --------------------------------------------------

@lru_cache(maxsize=1)
def _get_engine():
    """
    Create one reusable SQLAlchemy engine.

    Reads APP_DATABASE_URL, requires TLS, uses psycopg,
    and applies bounded connection/query timeouts.
    """

    database_url = os.getenv("APP_DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "APP_DATABASE_URL environment variable is missing."
        )

    url = make_url(database_url)

    # Ensure SQLAlchemy uses psycopg 3.
    if url.drivername in ("postgresql", "postgres"):
        url = url.set(drivername="postgresql+psycopg")

    if url.drivername != "postgresql+psycopg":
        raise ValueError(
            "APP_DATABASE_URL must use PostgreSQL with psycopg."
        )

    # Require encrypted database connections.
    sslmode = url.query.get("sslmode", "").lower()

    if sslmode not in ("require", "verify-ca", "verify-full"):
        raise ValueError(
            "The PostgreSQL connection must require TLS."
        )

    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=2,
        max_overflow=0,
        pool_timeout=10,
        pool_recycle=300,
        connect_args={
            "connect_timeout": 10,
        },
    )


# --------------------------------------------------
# INPUT VALIDATION
# --------------------------------------------------

def _validate_customer_state(customer_state):
    """
    Accept None or one of the 27 uppercase Brazilian
    state codes. Reject all other inputs.
    """

    if customer_state is None:
        return

    if (
            not isinstance(customer_state, str)
            or customer_state not in STATES
    ):
        raise ValueError(
            "Invalid customer state. "
            "Expected None or a valid uppercase Brazilian state code."
        )


# --------------------------------------------------
# QUERY 1: MONTHLY MERCHANDISE VALUE
# --------------------------------------------------

_MONTHLY_REVENUE_QUERY = text("""
                              SELECT
                                  DATE_TRUNC('month', f.purchased_at)::date AS month,

        SUM(f.price) AS merchandise_value,

        COUNT(DISTINCT f.order_id) AS orders

                              FROM analytics_marts.fct_order_items AS f

                                  INNER JOIN analytics_marts.dim_customers AS c
                              ON f.customer_id = c.customer_id

                              WHERE
                                  LOWER(f.order_status) NOT IN (
                                  'canceled',
                                  'unavailable'
                                  )

                                AND (
                                  CAST(:customer_state AS VARCHAR(2)) IS NULL
                                 OR c.customer_state = CAST(:customer_state AS VARCHAR(2))
                                  )

                              GROUP BY
                                  DATE_TRUNC('month', f.purchased_at)::date

                              ORDER BY
                                  month ASC
                              """).bindparams(
    bindparam("customer_state", type_=String(2))
)


def get_monthly_revenue(customer_state: str | None) -> pd.DataFrame:
    """
    Return monthly merchandise value and distinct order counts.

    Args:
        customer_state:
            None for all states, or a valid uppercase state code.

    Returns:
        DataFrame containing:
            month
            merchandise_value
            orders
    """

    _validate_customer_state(customer_state)

    engine = _get_engine()

    with engine.connect() as connection:
        results = pd.read_sql_query(
            _MONTHLY_REVENUE_QUERY,
            connection,
            params={
                "customer_state": customer_state
            },
        )

    # Guarantee the expected output schema, including
    # when the query returns zero rows.
    return results.reindex(columns=MONTHLY_COLUMNS)


# --------------------------------------------------
# QUERY 2: MERCHANDISE VALUE BY PRODUCT CATEGORY
# --------------------------------------------------

_CATEGORY_REVENUE_QUERY = text("""
                               SELECT
                                   COALESCE(
                                           p.product_category,
                                           'unknown'
                                   ) AS product_category,

                                   SUM(f.price) AS merchandise_value,

                                   COUNT(DISTINCT f.order_id) AS orders

                               FROM analytics_marts.fct_order_items AS f

                                        INNER JOIN analytics_marts.dim_customers AS c
                                                   ON f.customer_id = c.customer_id

                                        LEFT JOIN analytics_marts.dim_products AS p
                                                  ON f.product_id = p.product_id

                               WHERE
                                   LOWER(f.order_status) NOT IN (
                                                                 'canceled',
                                                                 'unavailable'
                                       )

                                 AND (
                                   CAST(:customer_state AS VARCHAR(2)) IS NULL
                                       OR c.customer_state = CAST(:customer_state AS VARCHAR(2))
                                   )

                               GROUP BY
                                   COALESCE(p.product_category, 'unknown')

                               ORDER BY
                                   merchandise_value DESC,
                                   product_category ASC
                               """).bindparams(
    bindparam("customer_state", type_=String(2))
)


def get_category_revenue(customer_state: str | None) -> pd.DataFrame:
    """
    Return merchandise value and distinct order counts
    grouped by product category.

    Args:
        customer_state:
            None for all states, or a valid uppercase state code.

    Returns:
        DataFrame containing:
            product_category
            merchandise_value
            orders
    """

    _validate_customer_state(customer_state)

    engine = _get_engine()

    with engine.connect() as connection:
        results = pd.read_sql_query(
            _CATEGORY_REVENUE_QUERY,
            connection,
            params={
                "customer_state": customer_state
            },
        )

    return results.reindex(columns=CATEGORY_COLUMNS)
