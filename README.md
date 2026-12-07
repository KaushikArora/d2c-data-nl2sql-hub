# D2C Data Pipeline, NL-to-SQL & Demand Forecasting Hub (`d2c-data-nl2sql-hub`)

End-to-end D2C analytics & applied AI starter built with **Python (`pandas`, `numpy`)**, **SQL**, **Apache Airflow**, and **LLM-powered Natural-Language-to-SQL** guardrails.

## Components

- **ELT Pipeline (`src/etl/d2c_pipeline.py`) & Airflow DAG (`dags/d2c_sales_etl_dag.py`)**: Cleans raw D2C order streams, enriches customer cohort & repeat-order flags, and outputs warehouse-ready `fact_orders` and `sku_summary` tables.
- **BI & Growth SQL (`sql/growth_supply_chain_kpis.sql`)**: Ready-to-run BigQuery / Snowflake / Metabase queries for cohort retention, category AOV, and repeat-purchase rate.
- **NL-to-SQL Assistant & Forecasting (`src/ai/nl2sql_assistant.py`)**: Schema-grounded NL-to-SQL translator supporting GPT-4 / Claude / Gemini callbacks with strict read-only `SELECT` validation, plus a `numpy`-backed 14-day SKU demand + safety-stock forecaster.

## Running Tests

```bash
pip install -r requirements.txt
PYTHONPATH=. pytest -v
```
