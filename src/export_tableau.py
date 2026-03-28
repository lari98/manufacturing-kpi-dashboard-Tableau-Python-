"""
Tableau Export Module
Prepares and exports data in Tableau-optimized format with proper
data types, hierarchies, and calculated fields pre-computed.
"""

import pandas as pd
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
_DEFAULT_DB_DIR = os.path.join(BASE_DIR, "data", "processed")
DB_PATH = os.path.join(os.environ.get("MFG_DB_DIR", _DEFAULT_DB_DIR), "manufacturing.db")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")


def export_for_tableau():
    """Create Tableau-ready CSV and Excel exports."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM production_enriched", conn)
    conn.close()

    df["date"] = pd.to_datetime(df["date"])

    # --- Main fact table for Tableau ---
    tableau_cols = [
        "date", "year", "month", "month_name", "week", "weekday",
        "shift_id", "shift_name",
        "machine_id", "machine_name", "machine_type",
        "product_id", "product_name",
        "total_parts", "good_parts", "defective_parts",
        "yield_rate", "oee_pct", "availability_pct", "performance_pct", "quality_pct",
        "actual_cycle_sec", "target_cycle_sec",
        "planned_downtime_min", "unplanned_downtime_min",
        "energy_kwh", "parts_per_hour", "energy_per_part",
        "scrap_rate_pct", "downtime_pct", "oee_category",
    ]

    tableau_df = df[tableau_cols].copy()

    # Rename for Tableau-friendly headers
    rename_map = {
        "oee_pct": "OEE %",
        "availability_pct": "Availability %",
        "performance_pct": "Performance %",
        "quality_pct": "Quality %",
        "yield_rate": "Yield Rate %",
        "scrap_rate_pct": "Scrap Rate %",
        "downtime_pct": "Downtime %",
        "total_parts": "Total Parts",
        "good_parts": "Good Parts",
        "defective_parts": "Defective Parts",
        "actual_cycle_sec": "Actual Cycle Time (sec)",
        "target_cycle_sec": "Target Cycle Time (sec)",
        "planned_downtime_min": "Planned Downtime (min)",
        "unplanned_downtime_min": "Unplanned Downtime (min)",
        "energy_kwh": "Energy (kWh)",
        "parts_per_hour": "Parts per Hour",
        "energy_per_part": "Energy per Part (kWh)",
        "oee_category": "OEE Category",
        "date": "Date",
        "year": "Year",
        "month": "Month",
        "month_name": "Month Name",
        "week": "Week",
        "weekday": "Weekday",
        "shift_id": "Shift ID",
        "shift_name": "Shift",
        "machine_id": "Machine ID",
        "machine_name": "Machine",
        "machine_type": "Machine Type",
        "product_id": "Product ID",
        "product_name": "Product",
    }
    tableau_df = tableau_df.rename(columns=rename_map)

    # Export as CSV
    csv_path = os.path.join(OUTPUT_DIR, "tableau_export.csv")
    tableau_df.to_csv(csv_path, index=False)
    print(f"Tableau CSV export: {csv_path} ({len(tableau_df):,} rows)")

    # Export as Excel with multiple sheets
    excel_path = os.path.join(OUTPUT_DIR, "tableau_export.xlsx")
    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        tableau_df.to_excel(writer, sheet_name="Production Data", index=False)

        # Summary sheet
        summary = tableau_df.groupby(["Machine ID", "Machine"]).agg({
            "OEE %": "mean",
            "Yield Rate %": "mean",
            "Total Parts": "sum",
            "Defective Parts": "sum",
            "Energy (kWh)": "sum",
        }).reset_index().round(2)
        summary.to_excel(writer, sheet_name="Machine Summary", index=False)

        # Monthly trend
        monthly = tableau_df.groupby(["Year", "Month", "Month Name"]).agg({
            "OEE %": "mean",
            "Total Parts": "sum",
            "Defective Parts": "sum",
            "Energy (kWh)": "sum",
        }).reset_index().round(2)
        monthly.to_excel(writer, sheet_name="Monthly Trend", index=False)

    print(f"Tableau Excel export: {excel_path}")
    print(f"\nTo use in Tableau:")
    print(f"  1. Open Tableau Desktop")
    print(f"  2. Connect to 'Text file' → select tableau_export.csv")
    print(f"  3. Or connect to 'Microsoft Excel' → select tableau_export.xlsx")
    print(f"  4. Drag fields to build your dashboards")


if __name__ == "__main__":
    export_for_tableau()
