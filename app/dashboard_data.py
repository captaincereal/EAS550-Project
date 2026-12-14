"""Fetch and cache the two dashboard query results."""

from datetime import datetime, timezone

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

STATES = "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split()


# Separate entries for each state and All states. Expiry doesn't refresh an idle page.
@st.cache_data(ttl=300, max_entries=28, show_spinner=False)
def load_dashboard_data(state):
    if state is not None and state not in STATES:
        raise ValueError("Unknown customer state.")

    # Import here so the page can show a useful error before the backend is ready.
    from app.queries import get_monthly_revenue, get_category_revenue

    monthly = get_monthly_revenue(state)[["month", "merchandise_value", "orders"]].copy()
    categories = get_category_revenue(state)[["product_category", "merchandise_value", "orders"]].copy()
    monthly["month"] = pd.to_datetime(monthly["month"], errors="raise").dt.normalize()

    # Check the few assumptions needed to display trustworthy totals.
    if monthly.empty != categories.empty:
        raise ValueError("The queries disagree about whether orders exist.")
    if monthly["month"].isna().any() or not monthly["month"].dt.is_month_start.all():
        raise ValueError("Each month must be a first-of-month date.")
    if monthly["month"].duplicated().any():
        raise ValueError("Monthly results contain duplicate months.")
    if categories["product_category"].isna().any() or categories["product_category"].duplicated().any():
        raise ValueError("Categories must be present and unique.")

    for table in (monthly, categories):
        table["merchandise_value"] = pd.to_numeric(table["merchandise_value"], errors="raise").astype(float)
        table["orders"] = pd.to_numeric(table["orders"], errors="raise")
        amounts = table[["merchandise_value", "orders"]]
        if amounts.isna().any().any() or (amounts < 0).any().any():
            raise ValueError("Amounts and counts must be present and nonnegative.")
        if amounts.isin([float("inf"), float("-inf")]).any().any():
            raise ValueError("Amounts and counts must be finite.")
        if (table["orders"] % 1 != 0).any():
            raise ValueError("Order counts must be whole numbers.")
        table["orders"] = table["orders"].astype(int)

    # Reconcile the money, not category order counts, which can overlap.
    monthly_total = round(monthly["merchandise_value"].sum(), 2)
    category_total = round(categories["merchandise_value"].sum(), 2)
    if monthly_total != category_total:
        raise ValueError("Monthly and category item totals disagree.")

    monthly = monthly.sort_values("month")
    categories = categories.sort_values(["merchandise_value", "product_category"], ascending=[False, True])
    # A cache hit keeps this fetch time. It isn't the source data's update time.
    return monthly, categories, datetime.now(timezone.utc)
