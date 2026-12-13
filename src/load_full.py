import argparse
import csv
import os
from pathlib import Path

import psycopg2
from psycopg2.extras import execute_values

# Project directories.
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

# Load in foreign-key dependency order.
TABLES = [
    "customers",
    "sellers",
    "products",
    "orders",
    "order_items",
]

CSV_COLUMNS = {
    "customers": [
        "customer_id",
        "customer_unique_id",
        "customer_state",
    ],
    "sellers": [
        "seller_id",
        "seller_state",
    ],
    "products": [
        "product_id",
        "product_category_name",
    ],
    "orders": [
        "order_id",
        "customer_id",
        "order_status",
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "order_items": [
        "order_id",
        "order_item_id",
        "product_id",
        "seller_id",
        "shipping_limit_date",
        "price",
        "freight_value",
    ],
}

# Minimum expected sizes to prevent accidentally loading fixtures.
MINIMUM_ROWS = {
    "customers": 50000,
    "sellers": 1000,
    "products": 10000,
    "orders": 50000,
    "order_items": 50000,
}

BATCH_SIZE = 2000


def get_connection():
    required = [
        "DB_HOST",
        "DB_PORT",
        "DB_USER",
        "DB_PASSWORD",
        "DB_NAME",
    ]

    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError(
            f"Missing database environment variables: {missing}"
        )

    return psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        dbname=os.environ["DB_NAME"],
        sslmode="require",
        connect_timeout=15,
    )


def csv_path(table):
    return DATA_DIR / f"olist_{table}_dataset.csv"


def inspect_csv(table):
    """Validate headers and count records before modifying Neon."""
    path = csv_path(table)

    if not path.exists():
        raise FileNotFoundError(f"Missing CSV: {path}")

    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError(f"CSV has no headers: {path}")

        missing = [
            column
            for column in CSV_COLUMNS[table]
            if column not in reader.fieldnames
        ]

        if missing:
            raise ValueError(
                f"{path.name} is missing columns: {missing}"
            )

        count = sum(1 for _ in reader)

    if count < MINIMUM_ROWS[table]:
        raise ValueError(
            f"{path.name} has only {count} rows. "
            f"Expected at least {MINIMUM_ROWS[table]}. "
            "Refusing to replace the database."
        )

    print(f"{table}: {count:,} source rows verified.")
    return count


def load_csv(cursor, table):
    """Bulk-load a CSV in batches."""
    path = csv_path(table)
    columns = CSV_COLUMNS[table]

    column_names = ", ".join(f'"{c}"' for c in columns)
    query = (
        f'INSERT INTO public."{table}" '
        f'({column_names}) VALUES %s'
    )

    inserted = 0
    batch = []

    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            values = tuple(
                row[column] if row[column] != "" else None
                for column in columns
            )

            batch.append(values)

            if len(batch) >= BATCH_SIZE:
                execute_values(
                    cursor, query, batch, page_size=BATCH_SIZE
                )
                inserted += len(batch)
                batch.clear()

        if batch:
            execute_values(
                cursor, query, batch, page_size=BATCH_SIZE
            )
            inserted += len(batch)

    print(f"Loaded {inserted:,} rows into {table}.")
    return inserted


def verify_database(cursor, expected_counts):
    print("\nVerifying Neon row counts...")

    for table in TABLES:
        cursor.execute(
            f'SELECT COUNT(*) FROM public."{table}"'
        )
        actual = cursor.fetchone()[0]
        expected = expected_counts[table]

        print(f"{table}: {actual:,} / {expected:,}")

        if actual != expected:
            raise ValueError(
                f"Row count mismatch for {table}: "
                f"expected {expected}, got {actual}"
            )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--confirm-replace",
        action="store_true",
        help="Confirm replacement of existing public raw data.",
    )
    args = parser.parse_args()

    if not args.confirm_replace:
        parser.error(
            "Database replacement requires --confirm-replace"
        )

    print(f"Using full dataset directory: {DATA_DIR}")

    # Validate all CSVs before connecting or modifying the database.
    expected_counts = {
        table: inspect_csv(table)
        for table in TABLES
    }

    print("\nWARNING: This will replace existing raw table data in Neon.")
    print("Existing table definitions and constraints will be preserved.")

    connection = None

    try:
        connection = get_connection()

        # A single transaction: failure rolls back the replacement.
        with connection:
            with connection.cursor() as cursor:

                # Truncate all five related tables together.
                # No CASCADE and no DROP TABLE.
                cursor.execute("""
                               TRUNCATE TABLE
                                   public.order_items,
                        public.orders,
                        public.products,
                        public.sellers,
                        public.customers;
                               """)

                print("\nExisting raw data cleared.")

                for table in TABLES:
                    load_csv(cursor, table)

                verify_database(cursor, expected_counts)

        print("\nSUCCESS: Full Olist dataset loaded into Neon.")
        print("Transaction committed.")

    except Exception as error:
        print(f"\nLOAD FAILED: {error}")
        print("The transaction was rolled back.")
        raise

    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    main()
