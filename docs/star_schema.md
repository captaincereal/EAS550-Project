# Star schema for the Olist analytical model

![Star schema](star_schema.png)

The diagram source is [star_schema.mmd](star_schema.mmd). The models live in `dbt/models/marts/`.

The diagram's PK and FK labels describe logical keys and join paths. dbt data tests check uniqueness and relationships. These models don't create PostgreSQL primary-key or foreign-key constraints on the analytical tables.

## Grain

`fct_order_items` has one row per order item line. A line is identified by `order_id` plus `order_item_id`, and `order_item_key` joins the two into a single column. Order status and delivery fields repeat across all lines of the same order. The fact also stores purchased_at, delivered_at, and estimated_delivery_at, omitted from the diagram.

## Measures

| Column | Meaning | Additive |
|---|---|---|
| `price` | Item price in BRL | Yes |
| `freight_value` | Freight charged for the line in BRL | Yes |
| `line_total` | `price + freight_value` | Yes |
| `delivery_days` | Calendar date difference from purchase to customer delivery, null until delivered | Average once per delivered order for an order-level metric |
| `is_late` | Delivered after the estimated timestamp (a same-day delivery after a midnight estimate counts as late), null until delivered | Count distinct orders where true |

`order_id`, `order_item_id` and `order_status` sit on the fact as degenerate dimensions. They describe the line but don't have attributes worth their own table.

## Join paths

Each dimension joins to the fact on one column, and each join is many-to-one from fact to dimension.

| Fact column | Dimension | Dimension key |
|---|---|---|
| `customer_id` | `dim_customers` | `customer_id` |
| `product_id` | `dim_products` | `product_id` |
| `seller_id` | `dim_sellers` | `seller_id` |
| `purchase_date_key` | `dim_date` | `date_key` |

## How fanout is avoided

The fact is built from `stg_order_items` and takes order columns through a join to `stg_orders` on `order_id`. That key is unique in `stg_orders`, so the join can't multiply lines. Every dimension has a unique key by construction, so joining any of them to the fact can't multiply rows either.

No order-level amount is copied onto the lines. If one were, summing it per line would count it once per item. The source has none, so that risk doesn't come up. Orders should be counted with `count(distinct order_id)`, not `count(*)`.

I checked this against `fixtures/large`, which has 69 orders with more than one line. The fact has 850 rows against 850 source lines, and `sum(line_total)` matches the source to the cent.

## Design choices and what they cost

- **Customer key.** `dim_customers` is keyed on `customer_id`, which is one row per order in this dataset. A repeat buyer shows up under several `customer_id` values and shares one `customer_unique_id`. Use `count(distinct customer_unique_id)` for buyers.
- **Orders without items.** An order with no item lines has no row in the fact. The full Phase 1 sample has 153 of them, and `fixtures/large` has 6. Revenue is unaffected. Counts of all orders by status would miss them, so those would need to go to `stg_orders` directly.
- **Missing categories.** `dim_products` replaces a null category with `unknown`, so products with a missing category form a named group in reports.
- **Date dimension.** `dim_date` covers every day from the first to the last purchase and joins on purchase date only. Delivery dates stay as timestamps on the fact.
