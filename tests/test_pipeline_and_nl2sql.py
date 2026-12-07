from pathlib import Path

import pytest

from src.ai.nl2sql_assistant import UnsafeSQLError, forecast_sku_demand, generate_sql_from_question, validate_readonly_sql
from src.etl.d2c_pipeline import run_d2c_elt


def test_elt_computes_kpis_and_cohorts() -> None:
    raw = Path(__file__).resolve().parents[1] / "data" / "sample_d2c_orders.csv"
    fact_orders, sku_summary, kpis = run_d2c_elt(raw)
    assert len(fact_orders) == 7
    assert not sku_summary.empty
    assert kpis["total_orders"] == 7.0
    assert kpis["repeat_order_rate_pct"] > 0


def test_nl2sql_blocks_mutating_queries() -> None:
    with pytest.raises(UnsafeSQLError):
        validate_readonly_sql("DROP TABLE fact_orders;")


def test_nl2sql_generates_valid_cohort_query() -> None:
    res = generate_sql_from_question("Show monthly repeat purchase retention by cohort")
    assert res["sql"].upper().startswith("SELECT")
    assert "cohort_month" in res["sql"]


def test_sku_demand_forecast() -> None:
    raw = Path(__file__).resolve().parents[1] / "data" / "sample_d2c_orders.csv"
    fact_orders, _, _ = run_d2c_elt(raw)
    forecast = forecast_sku_demand(fact_orders, horizon_days=14)
    assert (forecast["recommended_stock_with_buffer"] >= forecast["projected_demand_units"]).all()
