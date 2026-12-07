import re
from typing import Callable, Dict, Optional

import numpy as np
import pandas as pd

SCHEMA_CONTEXT = """
Tables:
- fact_orders(order_id, customer_id, sku_id, category, order_date, quantity, net_revenue, cohort_month, order_month, is_repeat_order)
- sku_summary(sku_id, category, total_units, total_revenue, unique_customers, repeat_orders, avg_selling_price)
"""

FORBIDDEN_SQL_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|GRANT|REVOKE|MERGE)\b",
    re.IGNORECASE,
)


class UnsafeSQLError(ValueError):
    """Raised when generated SQL is not a safe read-only SELECT query."""


def validate_readonly_sql(sql: str) -> str:
    cleaned = sql.strip().rstrip(";")
    if not cleaned.lower().startswith(("select", "with")):
        raise UnsafeSQLError("Only SELECT / WITH read-only analytical queries are permitted.")
    if FORBIDDEN_SQL_RE.search(cleaned):
        raise UnsafeSQLError("Mutating or DDL SQL keywords are blocked.")
    if ";" in cleaned:
        raise UnsafeSQLError("Multiple SQL statements are not allowed.")
    return cleaned + ";"


def generate_sql_from_question(
    question: str,
    llm_fn: Optional[Callable[[str], str]] = None,
) -> Dict[str, str]:
    """
    Translate a natural-language business question into validated read-only SQL.
    Accepts any LLM callback (GPT-4, Claude, Gemini) or uses deterministic pattern routing offline.
    """
    if llm_fn is not None:
        prompt = f"Convert this analytics question to BigQuery/PostgreSQL SELECT SQL.\n{SCHEMA_CONTEXT}\nQuestion: {question}"
        candidate = llm_fn(prompt)
        return {"question": question, "sql": validate_readonly_sql(candidate), "engine": "llm"}

    q = question.lower()
    if "repeat" in q or "retention" in q:
        sql = (
            "SELECT cohort_month, COUNT(DISTINCT customer_id) AS customers, "
            "ROUND(100.0 * AVG(CASE WHEN is_repeat_order THEN 1 ELSE 0 END), 2) AS repeat_rate_pct "
            "FROM fact_orders GROUP BY cohort_month ORDER BY cohort_month"
        )
    elif "category" in q or "skincare" in q or "haircare" in q:
        sql = (
            "SELECT category, SUM(total_units) AS units_sold, ROUND(SUM(total_revenue), 2) AS revenue "
            "FROM sku_summary GROUP BY category ORDER BY revenue DESC"
        )
    else:
        sql = (
            "SELECT sku_id, category, total_units, total_revenue "
            "FROM sku_summary ORDER BY total_revenue DESC LIMIT 10"
        )

    return {"question": question, "sql": validate_readonly_sql(sql), "engine": "rule_fallback"}


def forecast_sku_demand(fact_orders: pd.DataFrame, horizon_days: int = 14) -> pd.DataFrame:
    """Simple rolling-velocity + safety-buffer demand forecast for D2C supply chain planning."""
    daily = (
        fact_orders.groupby(["sku_id", "order_date"], as_index=False)["quantity"]
        .sum()
        .sort_values(["sku_id", "order_date"])
    )
    rows = []
    for sku_id, grp in daily.groupby("sku_id"):
        vals = grp["quantity"].to_numpy(dtype=float)
        avg_daily = float(np.mean(vals[-7:])) if len(vals) >= 7 else float(np.mean(vals))
        std_daily = float(np.std(vals)) if len(vals) > 1 else 0.0
        expected_units = int(np.ceil(avg_daily * horizon_days))
        safety_stock = int(np.ceil(1.65 * std_daily * np.sqrt(horizon_days)))
        rows.append(
            {
                "sku_id": sku_id,
                "avg_daily_units": round(avg_daily, 2),
                "forecast_horizon_days": horizon_days,
                "projected_demand_units": expected_units,
                "recommended_stock_with_buffer": expected_units + safety_stock,
            }
        )
    return pd.DataFrame(rows).sort_values("projected_demand_units", ascending=False)
