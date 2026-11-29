-- one row per calendar day between the first and last purchase
with bounds as (
    select
        min(purchased_at)::date as first_day,
        max(purchased_at)::date as last_day
    from {{ ref('stg_orders') }}
),

days as (
    select generate_series(first_day, last_day, interval '1 day')::date as date_key
    from bounds
)

select
    date_key,
    extract(year from date_key)::int as year,
    extract(quarter from date_key)::int as quarter,
    extract(month from date_key)::int as month,
    to_char(date_key, 'FMMonth') as month_name,
    extract(isodow from date_key)::int as day_of_week,
    to_char(date_key, 'FMDay') as day_name,
    extract(isodow from date_key) in (6, 7) as is_weekend
from days
