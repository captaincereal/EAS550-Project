"""Run with: python -m streamlit run app/streamlit_app.py"""

from pathlib import Path
import sys

import pandas as pd
import streamlit as st
import logging
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.dashboard_data import STATES, load_dashboard_data

st.set_page_config(page_title="Olist sales explorer", layout="wide")
st.title("Olist sales explorer")
st.write("Item value ordered, by purchase month and product category.")

selected = st.sidebar.selectbox("Customer state", ["All states", *STATES])
st.sidebar.caption("This is the customer's location, not the seller's.")
st.sidebar.caption("Each state's results are cached for up to five minutes.")
# Matt's functions use None to mean no customer-state restriction.
state = None if selected == "All states" else selected

try:
    with st.spinner("Loading results..."):
        monthly, categories, fetched_at = load_dashboard_data(state)
except Exception as exc:
    logger.error(
        "Dashboard request failed: %s",
        type(exc).__name__,
    )
    st.error(
        "Results are temporarily unavailable. Please try again later."
    )
    st.stop()

if monthly.empty:
    st.info("No orders match this customer state in the current sample. Choose another state.")
    st.stop()

first_month = monthly["month"].min()
last_month = monthly["month"].max()
st.caption(f"{selected} | Purchase months: {first_month:%b %Y} - {last_month:%b %Y}")
st.caption(f"Results fetched: {fetched_at:%Y-%m-%d %H:%M:%S} UTC")

value_box, orders_box, categories_box = st.columns(3)
value_box.metric("Item value ordered (BRL)", f"R$ {monthly['merchandise_value'].sum():,.2f}")
# An order has one purchase month. Its category counts can overlap.
orders_box.metric("Orders with items", f"{monthly['orders'].sum():,}")
categories_box.metric("Product categories", f"{len(categories):,}")
st.caption("Item value excludes freight, canceled orders, and unavailable orders. It isn't payment revenue or profit.")

# Fill gaps in the returned range for plotting. This doesn't change the database.
months = pd.date_range(first_month, last_month, freq="MS")
monthly_plot = monthly.set_index("month").reindex(months, fill_value=0)
monthly_plot.index.name = "month"
monthly_plot = monthly_plot.reset_index()

left, right = st.columns(2)
with left:
    st.subheader("How does item value change over time?")
    st.line_chart(
        monthly_plot, x="month", y="merchandise_value",
        x_label="Purchase month", y_label="Item value (BRL)", height=320,
    )
    st.caption("Missing months inside the range are shown as zero. Endpoint months may be incomplete.")

with right:
    st.subheader("Which categories contribute the most?")
    st.bar_chart(
        categories.head(10), x="product_category", y="merchandise_value",
        x_label="Product category", y_label="Item value (BRL)",
        horizontal=True, sort="-merchandise_value", height=320,
    )
    st.caption("Up to 10 categories. All categories contribute to the totals above.")

with st.expander("View the aggregate data"):
    st.write("Monthly totals")
    st.dataframe(monthly, hide_index=True)
    st.write("All product categories")
    st.dataframe(categories, hide_index=True)
    st.caption("Category order counts overlap. Don't add them together.")

st.caption("Source: Olist Brazilian E-Commerce Public Dataset, CC BY-NC-SA 4.0. The chronological subset doesn't represent all Olist activity. Orders without item lines are absent.")
