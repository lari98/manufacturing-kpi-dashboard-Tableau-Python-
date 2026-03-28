"""
KPI Calculator Module
Computes manufacturing KPIs: OEE, MTBF, MTTR, Yield, Scrap Rate, etc.
Follows VDI 3423 (German standard for production equipment availability).
"""

import pandas as pd
import numpy as np
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
_DEFAULT_DB_DIR = os.path.join(BASE_DIR, "data", "processed")
DB_PATH = os.path.join(os.environ.get("MFG_DB_DIR", _DEFAULT_DB_DIR), "manufacturing.db")


class ManufacturingKPIs:
    """Calculate and analyze manufacturing KPIs."""

    def __init__(self, db_path=DB_PATH):
        self.conn = sqlite3.connect(db_path)
        self.production = pd.read_sql("SELECT * FROM production_enriched", self.conn)
        self.production["date"] = pd.to_datetime(self.production["date"])

    def close(self):
        self.conn.close()

    def overall_oee(self, start_date=None, end_date=None):
        """Calculate Overall Equipment Effectiveness (OEE = A x P x Q)."""
        df = self._filter_dates(start_date, end_date)
        availability = df["availability_pct"].mean() / 100
        performance = df["performance_pct"].mean() / 100
        quality = df["quality_pct"].mean() / 100
        oee = availability * performance * quality * 100
        return {
            "oee": round(oee, 2),
            "availability": round(availability * 100, 2),
            "performance": round(performance * 100, 2),
            "quality": round(quality * 100, 2),
        }

    def oee_by_machine(self):
        """OEE breakdown per machine."""
        grouped = self.production.groupby("machine_id").agg(
            avg_oee=("oee_pct", "mean"),
            avg_availability=("availability_pct", "mean"),
            avg_performance=("performance_pct", "mean"),
            avg_quality=("quality_pct", "mean"),
            total_parts=("total_parts", "sum"),
        ).reset_index().sort_values("avg_oee", ascending=False)
        return grouped.round(2)

    def oee_trend(self, period="W"):
        """OEE trend over time (W=weekly, M=monthly)."""
        df = self.production.set_index("date")
        trend = df.resample(period).agg(
            avg_oee=("oee_pct", "mean"),
            total_parts=("total_parts", "sum"),
            total_defective=("defective_parts", "sum"),
        ).reset_index()
        trend["yield_rate"] = ((trend["total_parts"] - trend["total_defective"]) / trend["total_parts"] * 100).round(2)
        return trend

    def mtbf_mttr(self):
        """
        Mean Time Between Failures (MTBF) and Mean Time To Repair (MTTR).
        Approximated from downtime events data.
        """
        df = self.production[self.production["unplanned_downtime_min"] > 0]
        machine_stats = df.groupby("machine_id").agg(
            failure_count=("unplanned_downtime_min", "count"),
            total_repair_time=("unplanned_downtime_min", "sum"),
            total_operating_time=("available_time_min", "sum"),
        ).reset_index()

        machine_stats["mtbf_hours"] = (machine_stats["total_operating_time"] / machine_stats["failure_count"] / 60).round(1)
        machine_stats["mttr_min"] = (machine_stats["total_repair_time"] / machine_stats["failure_count"]).round(1)
        return machine_stats

    def shift_performance(self):
        """Compare performance across shifts (Frühschicht/Spätschicht/Nachtschicht)."""
        return self.production.groupby("shift_name").agg(
            avg_oee=("oee_pct", "mean"),
            avg_yield=("yield_rate", "mean"),
            avg_parts=("total_parts", "mean"),
            avg_downtime=("unplanned_downtime_min", "mean"),
            total_shifts=("shift_id", "count"),
        ).reset_index().round(2)

    def defect_pareto(self, top_n=10):
        """Pareto analysis of defect types."""
        df = self.production[self.production["defect_breakdown"].notna() & (self.production["defect_breakdown"] != "")]
        all_defects = {}
        for _, row in df.iterrows():
            try:
                breakdown = eval(row["defect_breakdown"])
                for defect_type, count in breakdown.items():
                    all_defects[defect_type] = all_defects.get(defect_type, 0) + count
            except:
                continue

        pareto = pd.DataFrame(
            [(k, v) for k, v in all_defects.items()],
            columns=["defect_type", "count"]
        ).sort_values("count", ascending=False).head(top_n)

        pareto["cumulative_pct"] = (pareto["count"].cumsum() / pareto["count"].sum() * 100).round(1)
        return pareto

    def energy_efficiency(self):
        """Energy consumption analysis per machine and product."""
        by_machine = self.production.groupby("machine_id").agg(
            total_kwh=("energy_kwh", "sum"),
            total_parts=("total_parts", "sum"),
        ).reset_index()
        by_machine["kwh_per_part"] = (by_machine["total_kwh"] / by_machine["total_parts"]).round(4)

        by_product = self.production.groupby("product_name").agg(
            total_kwh=("energy_kwh", "sum"),
            total_parts=("total_parts", "sum"),
        ).reset_index()
        by_product["kwh_per_part"] = (by_product["total_kwh"] / by_product["total_parts"]).round(4)

        return {"by_machine": by_machine, "by_product": by_product}

    def executive_summary(self):
        """Generate executive KPI summary."""
        oee = self.overall_oee()
        total_parts = self.production["total_parts"].sum()
        good_parts = self.production["good_parts"].sum()
        total_energy = self.production["energy_kwh"].sum()
        total_downtime = self.production["unplanned_downtime_min"].sum()

        return {
            "period": f"{self.production['date'].min().date()} to {self.production['date'].max().date()}",
            "total_production_runs": len(self.production),
            "total_parts_produced": int(total_parts),
            "total_good_parts": int(good_parts),
            "overall_yield_pct": round(good_parts / total_parts * 100, 2),
            "overall_oee_pct": oee["oee"],
            "oee_availability": oee["availability"],
            "oee_performance": oee["performance"],
            "oee_quality": oee["quality"],
            "total_unplanned_downtime_hours": round(total_downtime / 60, 1),
            "total_energy_kwh": round(total_energy, 0),
            "energy_per_part_kwh": round(total_energy / total_parts, 4),
        }

    def _filter_dates(self, start_date=None, end_date=None):
        df = self.production.copy()
        if start_date:
            df = df[df["date"] >= pd.Timestamp(start_date)]
        if end_date:
            df = df[df["date"] <= pd.Timestamp(end_date)]
        return df


def main():
    kpis = ManufacturingKPIs()

    print("=" * 60)
    print("MANUFACTURING KPI REPORT")
    print("=" * 60)

    summary = kpis.executive_summary()
    print(f"\nPeriod: {summary['period']}")
    print(f"Total Runs: {summary['total_production_runs']:,}")
    print(f"Total Parts: {summary['total_parts_produced']:,}")
    print(f"Yield Rate: {summary['overall_yield_pct']}%")
    print(f"\nOEE: {summary['overall_oee_pct']}%")
    print(f"  Availability: {summary['oee_availability']}%")
    print(f"  Performance: {summary['oee_performance']}%")
    print(f"  Quality: {summary['oee_quality']}%")

    print(f"\nDowntime: {summary['total_unplanned_downtime_hours']:,.0f} hours")
    print(f"Energy: {summary['total_energy_kwh']:,.0f} kWh ({summary['energy_per_part_kwh']} kWh/part)")

    print("\n--- OEE by Machine ---")
    print(kpis.oee_by_machine().to_string(index=False))

    print("\n--- Shift Performance ---")
    print(kpis.shift_performance().to_string(index=False))

    print("\n--- Defect Pareto ---")
    print(kpis.defect_pareto().to_string(index=False))

    kpis.close()


if __name__ == "__main__":
    main()
