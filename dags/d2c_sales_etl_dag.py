"""
Airflow DAG for daily D2C ELT pipeline:
1. Extract & clean raw order CSVs / API exports with pandas/numpy
2. Load fact_orders & sku_summary into warehouse (BigQuery/Snowflake)
3. Refresh SKU demand forecasts
"""

from datetime import datetime, timedelta
from pathlib import Path

try:
    from airflow import DAG
    from airflow.operators.python import PythonOperator
except ImportError:  # Allows importing/inspecting DAG structure without Airflow installed locally
    DAG = None
    PythonOperator = None

from src.ai.nl2sql_assistant import forecast_sku_demand
from src.etl.d2c_pipeline import run_d2c_elt


def task_run_elt(**_context) -> None:
    raw_path = Path(__file__).resolve().parents[1] / "data" / "sample_d2c_orders.csv"
    fact_orders, sku_summary, kpis = run_d2c_elt(raw_path)
    forecast = forecast_sku_demand(fact_orders, horizon_days=14)
    print(f"ELT complete: {kpis}, forecasted SKUs: {len(forecast)}")


if DAG is not None:
    default_args = {
        "owner": "data-engineering",
        "depends_on_past": False,
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
    }

    with DAG(
        dag_id="d2c_daily_sales_elt",
        default_args=default_args,
        description="Daily D2C order ELT, cohort enrichment, and SKU demand forecasting",
        schedule_interval="0 6 * * *",
        start_date=datetime(2026, 1, 1),
        catchup=False,
        tags=["d2c", "elt", "analytics"],
    ) as dag:
        run_elt_task = PythonOperator(
            task_id="run_d2c_elt_and_forecast",
            python_callable=task_run_elt,
        )
