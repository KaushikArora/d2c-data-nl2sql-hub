from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import pandas as pd


def run_d2c_elt(raw_orders_path: Path) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, float]]:
    """
    Clean raw D2C order data, compute SKU-level revenue & repeat-customer flags,
    and output warehouse-ready tables (fact_orders, sku_summary).
    """
    df = pd.read_csv(raw_orders_path, parse_dates=["order_date"])
    df = df.dropna(subset=["order_id", "customer_id", "sku_id", "net_revenue"]).copy()
    df["net_revenue"] = pd.to_numeric(df["net_revenue"], errors="coerce").fillna(0.0)
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(1).astype(int)
    df = df[df["net_revenue"] > 0]

    # Cohort & repeat purchase enrichment
    first_order = df.groupby("customer_id")["order_date"].transform("min")
    df["cohort_month"] = first_order.dt.to_period("M").astype(str)
    df["order_month"] = df["order_date"].dt.to_period("M").astype(str)
    df["is_repeat_order"] = df["order_date"] > first_order

    sku_summary = (
        df.groupby(["sku_id", "category"], as_index=False)
        .agg(
            total_units=("quantity", "sum"),
            total_revenue=("net_revenue", "sum"),
            unique_customers=("customer_id", "nunique"),
            repeat_orders=("is_repeat_order", "sum"),
        )
        .sort_values("total_revenue", ascending=False)
    )
    sku_summary["avg_selling_price"] = np.round(
        sku_summary["total_revenue"] / np.maximum(sku_summary["total_units"], 1), 2
    )

    kpis = {
        "total_orders": float(df["order_id"].nunique()),
        "total_revenue": float(np.round(df["net_revenue"].sum(), 2)),
        "aov": float(np.round(df.groupby("order_id")["net_revenue"].sum().mean(), 2)),
        "repeat_order_rate_pct": float(np.round(df["is_repeat_order"].mean() * 100, 2)),
    }
    return df, sku_summary, kpis
