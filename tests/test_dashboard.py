"""UI contract tests. These don't certify PostgreSQL integration."""

from decimal import Decimal
from pathlib import Path
from types import ModuleType
import unittest
from unittest.mock import Mock, patch

import pandas as pd
import pyarrow.ipc as ipc
from streamlit.testing.v1 import AppTest

from app.dashboard_data import load_dashboard_data


ROOT = Path(__file__).resolve().parents[1]


def monthly(state=None):
    return pd.DataFrame({
        "month": ["2017-01-01", "2017-03-01"],
        "merchandise_value": [Decimal("80.25"), Decimal("19.75")] if state is None else [Decimal("20.00"), Decimal("10.00")],
        "orders": [2, 1] if state is None else [1, 1],
    })


def categories(state=None):
    return pd.DataFrame({
        "product_category": ["books", "home"],
        "merchandise_value": [Decimal("60.00"), Decimal("40.00")] if state is None else [Decimal("20.00"), Decimal("10.00")],
        # Counts overlap across categories. Use monthly counts for the KPI.
        "orders": [2, 2] if state is None else [1, 1],
    })


def chart_data(app, index):
    chart = app.get("vega_lite_chart")[index].proto
    return ipc.open_stream(chart.datasets[0].data.data).read_all().to_pandas()


class DashboardTests(unittest.TestCase):
    def setUp(self):
        load_dashboard_data.clear()
        self.backend = ModuleType("app.queries")
        self.backend.get_monthly_revenue = Mock(side_effect=monthly)
        self.backend.get_category_revenue = Mock(side_effect=categories)
        self.modules = patch.dict("sys.modules", {"app.queries": self.backend})
        self.modules.start()

    def tearDown(self):
        self.modules.stop()
        load_dashboard_data.clear()

    def app(self):
        return AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=20).run()

    def test_filter_updates_both_queries_charts_and_kpis(self):
        app = self.app()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.get("vega_lite_chart")), 2)
        self.assertEqual(app.metric[0].value, "R$ 100.00")
        self.assertEqual(app.metric[1].value, "3")
        self.assertEqual(chart_data(app, 0)["merchandise_value"].tolist(), [80.25, 0.0, 19.75])
        self.assertEqual(chart_data(app, 1)["merchandise_value"].sum(), 100)
        app.selectbox[0].select("SP").run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.metric[0].value, "R$ 30.00")
        self.assertEqual(app.metric[1].value, "2")
        self.assertEqual(chart_data(app, 0)["merchandise_value"].tolist(), [20.0, 0.0, 10.0])
        self.assertEqual(chart_data(app, 1)["merchandise_value"].sum(), 30)
        self.backend.get_monthly_revenue.assert_called_with("SP")
        self.backend.get_category_revenue.assert_called_with("SP")

    def test_cache_separates_states_and_reuses_an_existing_state(self):
        app = self.app()
        app.selectbox[0].select("SP").run()
        app.selectbox[0].select("All states").run()
        self.assertEqual(self.backend.get_monthly_revenue.call_count, 2)
        self.assertEqual(self.backend.get_category_revenue.call_count, 2)
        self.assertEqual(app.metric[0].value, "R$ 100.00")

    def test_empty_results_have_no_misleading_metrics_or_charts(self):
        self.backend.get_monthly_revenue.side_effect = lambda state: monthly().iloc[:0]
        self.backend.get_category_revenue.side_effect = lambda state: categories().iloc[:0]
        app = self.app()
        self.assertEqual(len(app.exception), 0)
        self.assertIn("No orders match", app.info[0].value)
        self.assertEqual(len(app.metric), 0)
        self.assertEqual(len(app.get("vega_lite_chart")), 0)

    def test_error_does_not_expose_backend_details_and_is_not_cached(self):
        secret = "postgresql://owner:private-password@private-host/database"
        self.backend.get_monthly_revenue.side_effect = RuntimeError(secret)
        app = self.app()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.error), 1)
        self.assertNotIn(secret, str(app))
        self.backend.get_monthly_revenue.side_effect = monthly
        app.run()
        self.assertEqual(len(app.error), 0)
        self.assertEqual(app.metric[0].value, "R$ 100.00")

    def test_partial_category_results_are_rejected(self):
        self.backend.get_category_revenue.side_effect = lambda state: categories().iloc[:1]
        app = self.app()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.error), 1)
        self.assertEqual(len(app.metric), 0)

    def test_one_cent_difference_is_rejected(self):
        result = categories()
        result.loc[1, "merchandise_value"] += Decimal("0.01")
        self.backend.get_category_revenue.side_effect = None
        self.backend.get_category_revenue.return_value = result
        app = self.app()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.error), 1)
        self.assertEqual(len(app.metric), 0)

    def test_zero_item_value_is_valid(self):
        zero_monthly = monthly()
        zero_categories = categories()
        zero_monthly["merchandise_value"] = 0
        zero_categories["merchandise_value"] = 0
        self.backend.get_monthly_revenue.side_effect = None
        self.backend.get_category_revenue.side_effect = None
        self.backend.get_monthly_revenue.return_value = zero_monthly
        self.backend.get_category_revenue.return_value = zero_categories
        app = self.app()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.error), 0)
        self.assertEqual(app.metric[0].value, "R$ 0.00")
        self.assertEqual(app.metric[1].value, "3")
        self.assertEqual(len(app.get("vega_lite_chart")), 2)

    def test_empty_results_still_require_columns(self):
        self.backend.get_monthly_revenue.side_effect = None
        self.backend.get_monthly_revenue.return_value = pd.DataFrame()
        self.backend.get_category_revenue.side_effect = lambda state: categories().iloc[:0]
        app = self.app()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.error), 1)
        self.assertEqual(len(app.info), 0)

    def test_only_one_empty_result_is_rejected(self):
        self.backend.get_monthly_revenue.side_effect = lambda state: monthly().iloc[:0]
        app = self.app()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.error), 1)
        self.assertEqual(len(app.info), 0)

    def test_fractional_order_count_is_rejected(self):
        result = monthly()
        result["orders"] = [2.5, 1]
        self.backend.get_monthly_revenue.side_effect = None
        self.backend.get_monthly_revenue.return_value = result
        with self.assertRaisesRegex(ValueError, "whole numbers"):
            load_dashboard_data(None)

    def test_month_times_do_not_drop_values_from_the_chart(self):
        result = monthly()
        result["month"] = ["2017-01-01 00:00:00", "2017-03-01 12:30:00"]
        self.backend.get_monthly_revenue.side_effect = None
        self.backend.get_monthly_revenue.return_value = result
        app = self.app()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.error), 0)
        self.assertEqual(chart_data(app, 0)["merchandise_value"].tolist(), [80.25, 0.0, 19.75])

    def test_two_times_in_the_same_month_are_duplicate_keys(self):
        result = monthly()
        result["month"] = ["2017-01-01 00:00:00", "2017-01-01 12:30:00"]
        self.backend.get_monthly_revenue.side_effect = None
        self.backend.get_monthly_revenue.return_value = result
        with self.assertRaisesRegex(ValueError, "duplicate months"):
            load_dashboard_data(None)

    def test_cache_hit_keeps_the_original_fetch_time(self):
        first_fetch = load_dashboard_data("SP")[2]
        cached_fetch = load_dashboard_data("SP")[2]
        self.assertEqual(first_fetch, cached_fetch)
        self.backend.get_monthly_revenue.assert_called_once_with("SP")
        self.backend.get_category_revenue.assert_called_once_with("SP")

    def test_invalid_state_never_reaches_the_backend(self):
        with self.assertRaises(ValueError):
            load_dashboard_data("SP' OR TRUE --")
        self.backend.get_monthly_revenue.assert_not_called()
        self.backend.get_category_revenue.assert_not_called()

    def test_missing_backend_has_a_safe_error(self):
        with patch.dict("sys.modules", {"app.queries": None}):
            app = self.app()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.error), 1)


if __name__ == "__main__":
    unittest.main()
