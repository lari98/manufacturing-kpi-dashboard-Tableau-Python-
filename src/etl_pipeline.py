"""
ETL Pipeline for Manufacturing KPI Dashboard
Extracts raw production data, transforms it, and loads into an analytics-ready format.
"""

import pandas as pd
import numpy as np
import sqlite3
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
# SQLite needs a local filesystem (not network mount) for reliable I/O
# In production, use a proper database server; for demo, use /tmp or local dir
_LOCAL_DB_DIR = os.environ.get("MFG_DB_DIR", PROCESSED_DIR)
DB_PATH = os.path.join(_LOCAL_DB_DIR, "manufacturing.db")


def extract():
    """Extract data from raw CSV files."""
    print("[EXTRACT] Reading raw data files...")
    production = pd.read_csv(os.path.join(RAW_DIR, "production_runs.csv"))
    machines = pd.read_csv(os.path.join(RAW_DIR, "machines.csv"))
    products = pd.read_csv(os.path.join(RAW_DIR, "products.csv"))

    print(f"  Production runs: {len(production):,} rows")
    print(f"  Machines: {len(machines)} rows")
    print(f"  Products: {len(products)} rows")
    return production, machines, products


def transform(production, machines, products):
    """Transform and enrich production data."""
    print("\n[TRANSFORM] Processing data...")

    df = production.copy()

    # Parse dates and add time dimensions
    df["date"] = pd.to_datetime(df["date"])
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["month_name"] = df["date"].dt.strftime("%B")
    df["week"] = df["date"].dt.isocalendar().week.astype(int)
    df["weekday"] = df["date"].dt.day_name()
    df["weekday_num"] = df["date"].dt.weekday
    df["is_weekend"] = df["weekday_num"] >= 5

    # Calculate derived metrics
    df["total_downtime_min"] = df["planned_downtime_min"] + df["unplanned_downtime_min"]
    df["downtime_pct"] = (df["unplanned_downtime_min"] / df["shift_duration_min"] * 100).round(2)
    df["scrap_rate_pct"] = ((df["defective_parts"] / df["total_parts"]) * 100).round(2)
    df["parts_per_hour"] = (df["total_parts"] / (df["available_time_min"] / 60)).round(1)
    df["energy_per_part"] = (df["energy_kwh"] / df["total_parts"]).round(4)

    # OEE classification
    df["oee_category"] = pd.cut(
        df["oee_pct"],
        bins=[0, 40, 60, 75, 85, 100],
        labels=["Critical", "Poor", "Acceptable", "Good", "World-Class"]
    )

    # -- Daily aggregation per machine --
    daily_machine = df.groupby(["date", "machine_id", "machine_name"]).agg(
        total_parts=("total_parts", "sum"),
        good_parts=("good_parts", "sum"),
        defective_parts=("defective_parts", "sum"),
        avg_oee=("oee_pct", "mean"),
        avg_cycle_sec=("actual_cycle_sec", "mean"),
        total_downtime_min=("unplanned_downtime_min", "sum"),
        total_energy_kwh=("energy_kwh", "sum"),
        shifts_run=("shift_id", "count"),
    ).reset_index()
    daily_machine["yield_rate"] = (daily_machine["good_parts"] / daily_machine["total_parts"] * 100).round(2)

    # -- Weekly aggregation --
    df_weekly = df.copy()
    df_weekly["year_week"] = df_weekly["date"].dt.strftime("%Y-W%V")
    weekly = df_weekly.groupby("year_week").agg(
        total_parts=("total_parts", "sum"),
        good_parts=("good_parts", "sum"),
        defective_parts=("defective_parts", "sum"),
        avg_oee=("oee_pct", "mean"),
        total_downtime_min=("unplanned_downtime_min", "sum"),
        total_energy_kwh=("energy_kwh", "sum"),
        production_days=("date", "nunique"),
    ).reset_index()
    weekly["yield_rate"] = (weekly["good_parts"] / weekly["total_parts"] * 100).round(2)

    # -- Monthly aggregation --
    monthly = df.groupby(["year", "month", "month_name"]).agg(
        total_parts=("total_parts", "sum"),
        good_parts=("good_parts", "sum"),
        defective_parts=("defective_parts", "sum"),
        avg_oee=("oee_pct", "mean"),
        total_downtime_min=("unplanned_downtime_min", "sum"),
        total_energy_kwh=("energy_kwh", "sum"),
        production_days=("date", "nunique"),
    ).reset_index()
    monthly["yield_rate"] = (monthly["good_parts"] / monthly["total_parts"] * 100).round(2)

    # -- Shift comparison --
    shift_summary = df.groupby(["shift_id", "shift_name"]).agg(
        avg_oee=("oee_pct", "mean"),
        avg_yield=("yield_rate", "mean"),
        total_parts=("total_parts", "sum"),
        avg_downtime=("unplanned_downtime_min", "mean"),
        avg_cycle=("actual_cycle_sec", "mean"),
    ).reset_index()

    # -- Product analysis --
    product_summary = df.groupby(["product_id", "product_name"]).agg(
        total_produced=("total_parts", "sum"),
        total_defective=("defective_parts", "sum"),
        avg_oee=("oee_pct", "mean"),
        avg_cycle=("actual_cycle_sec", "mean"),
    ).reset_index()
    product_summary["defect_rate_pct"] = (product_summary["total_defective"] / product_summary["total_produced"] * 100).round(2)

    print(f"  Enriched production: {len(df):,} rows with {len(df.columns)} columns")
    print(f"  Daily machine summary: {len(daily_machine):,} rows")
    print(f"  Weekly summary: {len(weekly)} rows")
    print(f"  Monthly summary: {len(monthly)} rows")

    return {
        "production_enriched": df,
        "daily_machine": daily_machine,
        "weekly_summary": weekly,
        "monthly_summary": monthly,
        "shift_summary": shift_summary,
        "product_summary": product_summary,
    }


def load(datasets):
    """Load transformed data into SQLite database and CSV files."""
    os.makedirs(PROCESSED_DIR, exist_ok=True)

    print("\n[LOAD] Saving processed data...")

    # Save to SQLite
    conn = sqlite3.connect(DB_PATH)
    for name, df in datasets.items():
        df_copy = df.copy()
        # Convert datetime columns to string for SQLite
        for col in df_copy.select_dtypes(include=["datetime64"]).columns:
            df_copy[col] = df_copy[col].astype(str)
        # Convert categorical to string
        for col in df_copy.select_dtypes(include=["category"]).columns:
            df_copy[col] = df_copy[col].astype(str)
        df_copy.to_sql(name, conn, if_exists="replace", index=False)
        print(f"  SQLite table '{name}': {len(df_copy):,} rows")
    conn.close()

    # Save key datasets as CSV for Tableau/Excel
    for name in ["production_enriched", "daily_machine", "weekly_summary", "monthly_summary"]:
        df = datasets[name].copy()
        for col in df.select_dtypes(include=["datetime64"]).columns:
            df[col] = df[col].astype(str)
        for col in df.select_dtypes(include=["category"]).columns:
            df[col] = df[col].astype(str)
        csv_path = os.path.join(PROCESSED_DIR, f"{name}.csv")
        df.to_csv(csv_path, index=False)
        print(f"  CSV '{name}.csv': {len(df):,} rows")

    print(f"\n  Database: {DB_PATH}")
    print("ETL pipeline complete!")


def main():
    production, machines, products = extract()
    datasets = transform(production, machines, products)
    load(datasets)

    # Print final statistics
    df = datasets["production_enriched"]
    print(f"\n=== Manufacturing Analytics Summary ===")
    print(f"  Period: {df['date'].min()} to {df['date'].max()}")
    print(f"  Total Production Runs: {len(df):,}")
    print(f"  Total Parts Produced: {df['total_parts'].sum():,}")
    print(f"  Overall Yield Rate: {(df['good_parts'].sum() / df['total_parts'].sum() * 100):.1f}%")
    print(f"  Average OEE: {df['oee_pct'].mean():.1f}%")
    print(f"  Total Energy Consumption: {df['energy_kwh'].sum():,.0f} kWh")


if __name__ == "__main__":
    main()
