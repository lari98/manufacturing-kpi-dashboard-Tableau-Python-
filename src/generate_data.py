"""
Manufacturing Data Generator
Generates realistic production data for an automotive parts factory.
Simulates 6 months of 3-shift production across 8 CNC machines.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

np.random.seed(42)

# --- Configuration ---
START_DATE = datetime(2025, 7, 1)
END_DATE = datetime(2025, 12, 31)
NUM_MACHINES = 8
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "raw")

# Machine definitions (CNC machines typical in German automotive)
MACHINES = [
    {"id": f"CNC-{i+1:03d}", "name": f"Mazak Integrex {100+i*50}",
     "type": "CNC Drehmaschine" if i < 4 else "CNC Fräsmaschine",
     "age_years": np.random.randint(2, 12),
     "base_oee": np.random.uniform(0.78, 0.92)}
    for i in range(NUM_MACHINES)
]

# Product types (automotive components)
PRODUCTS = [
    {"id": "P001", "name": "Kurbelwelle (Crankshaft)", "target_cycle_sec": 42, "complexity": "high"},
    {"id": "P002", "name": "Nockenwelle (Camshaft)", "target_cycle_sec": 38, "complexity": "high"},
    {"id": "P003", "name": "Bremsscheibe (Brake Disc)", "target_cycle_sec": 25, "complexity": "medium"},
    {"id": "P004", "name": "Getriebegehäuse (Gearbox Housing)", "target_cycle_sec": 55, "complexity": "high"},
    {"id": "P005", "name": "Radnabe (Wheel Hub)", "target_cycle_sec": 30, "complexity": "medium"},
    {"id": "P006", "name": "Pleuelstange (Connecting Rod)", "target_cycle_sec": 20, "complexity": "low"},
]

# Shift definitions (German 3-shift system)
SHIFTS = [
    {"id": "S1", "name": "Frühschicht", "start_hour": 6, "end_hour": 14},
    {"id": "S2", "name": "Spätschicht", "start_hour": 14, "end_hour": 22},
    {"id": "S3", "name": "Nachtschicht", "start_hour": 22, "end_hour": 6},
]

# Defect types
DEFECT_TYPES = [
    {"id": "D01", "name": "Maßabweichung (Dimensional)", "probability": 0.35},
    {"id": "D02", "name": "Oberflächenfehler (Surface)", "probability": 0.25},
    {"id": "D03", "name": "Rissbildung (Cracking)", "probability": 0.10},
    {"id": "D04", "name": "Gratbildung (Burr)", "probability": 0.20},
    {"id": "D05", "name": "Werkzeugverschleiß (Tool Wear)", "probability": 0.10},
]

# Downtime reasons
DOWNTIME_REASONS = [
    {"id": "DT01", "name": "Werkzeugwechsel (Tool Change)", "avg_minutes": 15, "frequency": 0.30},
    {"id": "DT02", "name": "Materialstau (Material Jam)", "avg_minutes": 25, "frequency": 0.15},
    {"id": "DT03", "name": "Wartung ungeplant (Unplanned Maintenance)", "avg_minutes": 60, "frequency": 0.10},
    {"id": "DT04", "name": "Qualitätsprüfung (Quality Check)", "avg_minutes": 20, "frequency": 0.20},
    {"id": "DT05", "name": "Umrüstung (Changeover)", "avg_minutes": 45, "frequency": 0.15},
    {"id": "DT06", "name": "Softwarefehler (Software Error)", "avg_minutes": 30, "frequency": 0.10},
]


def generate_production_runs():
    """Generate production run records for each shift/machine/day."""
    records = []
    current_date = START_DATE

    while current_date <= END_DATE:
        # Skip Sundays (common in German manufacturing)
        if current_date.weekday() == 6:
            current_date += timedelta(days=1)
            continue

        for machine in MACHINES:
            for shift in SHIFTS:
                # Some randomness: 5% chance machine is down for entire shift
                if np.random.random() < 0.05:
                    continue

                product = PRODUCTS[np.random.randint(0, len(PRODUCTS))]
                shift_duration_min = 480  # 8 hours

                # Calculate production based on machine OEE + noise
                seasonal_factor = 1.0 + 0.05 * np.sin(2 * np.pi * (current_date.month - 1) / 12)
                day_oee = machine["base_oee"] * seasonal_factor * np.random.uniform(0.85, 1.10)
                day_oee = min(day_oee, 0.98)

                # Night shift typically has slightly lower OEE
                if shift["id"] == "S3":
                    day_oee *= np.random.uniform(0.92, 0.98)

                # Older machines have more variability
                if machine["age_years"] > 8:
                    day_oee *= np.random.uniform(0.90, 1.0)

                target_cycle = product["target_cycle_sec"]
                actual_cycle = target_cycle * np.random.uniform(0.95, 1.15)

                # Available time after downtime events
                planned_downtime = np.random.uniform(15, 45)  # breaks, planned maintenance
                unplanned_downtime = 0

                # Downtime events
                downtime_events = []
                for dt in DOWNTIME_REASONS:
                    if np.random.random() < dt["frequency"] * 0.3:
                        duration = max(5, dt["avg_minutes"] * np.random.uniform(0.5, 1.8))
                        unplanned_downtime += duration
                        downtime_events.append({"reason": dt["name"], "duration_min": round(duration, 1)})

                available_time_min = shift_duration_min - planned_downtime - unplanned_downtime
                available_time_min = max(available_time_min, 60)

                # Parts produced
                max_parts = int((available_time_min * 60) / actual_cycle)
                performance_factor = np.random.uniform(0.85, 1.0)
                total_parts = int(max_parts * performance_factor)

                # Quality: defect rate varies by product complexity
                base_defect_rate = {"low": 0.008, "medium": 0.015, "high": 0.025}
                defect_rate = base_defect_rate[product["complexity"]] * np.random.uniform(0.5, 2.0)
                defective_parts = int(total_parts * defect_rate)
                good_parts = total_parts - defective_parts

                # Defect breakdown
                defect_breakdown = {}
                remaining_defects = defective_parts
                for dt in DEFECT_TYPES:
                    if remaining_defects <= 0:
                        break
                    count = int(defective_parts * dt["probability"] * np.random.uniform(0.5, 1.5))
                    count = min(count, remaining_defects)
                    if count > 0:
                        defect_breakdown[dt["name"]] = count
                        remaining_defects -= count

                # OEE components
                availability = available_time_min / (shift_duration_min - planned_downtime)
                performance = (total_parts * actual_cycle / 60) / available_time_min if available_time_min > 0 else 0
                quality = good_parts / total_parts if total_parts > 0 else 0
                oee = availability * performance * quality

                # Energy consumption (kWh) - varies by machine type
                base_kwh = 15 if "Dreh" in machine["type"] else 20
                energy_kwh = base_kwh * (shift_duration_min / 60) * np.random.uniform(0.8, 1.2)

                record = {
                    "date": current_date.strftime("%Y-%m-%d"),
                    "shift_id": shift["id"],
                    "shift_name": shift["name"],
                    "machine_id": machine["id"],
                    "machine_name": machine["name"],
                    "machine_type": machine["type"],
                    "product_id": product["id"],
                    "product_name": product["name"],
                    "shift_duration_min": shift_duration_min,
                    "planned_downtime_min": round(planned_downtime, 1),
                    "unplanned_downtime_min": round(unplanned_downtime, 1),
                    "available_time_min": round(available_time_min, 1),
                    "target_cycle_sec": target_cycle,
                    "actual_cycle_sec": round(actual_cycle, 2),
                    "total_parts": total_parts,
                    "good_parts": good_parts,
                    "defective_parts": defective_parts,
                    "yield_rate": round(quality * 100, 2),
                    "availability_pct": round(availability * 100, 2),
                    "performance_pct": round(performance * 100, 2),
                    "quality_pct": round(quality * 100, 2),
                    "oee_pct": round(oee * 100, 2),
                    "energy_kwh": round(energy_kwh, 2),
                    "downtime_events": str(downtime_events) if downtime_events else "",
                    "defect_breakdown": str(defect_breakdown) if defect_breakdown else "",
                }
                records.append(record)

        current_date += timedelta(days=1)

    return pd.DataFrame(records)


def generate_machine_master():
    """Generate machine master data."""
    return pd.DataFrame(MACHINES)


def generate_product_master():
    """Generate product master data."""
    return pd.DataFrame(PRODUCTS)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("Generating manufacturing data...")
    print(f"  Period: {START_DATE.date()} to {END_DATE.date()}")
    print(f"  Machines: {NUM_MACHINES}")
    print(f"  Shifts: 3 (Frühschicht, Spätschicht, Nachtschicht)")

    # Generate and save production data
    df_production = generate_production_runs()
    production_path = os.path.join(OUTPUT_DIR, "production_runs.csv")
    df_production.to_csv(production_path, index=False)
    print(f"\n  Production runs: {len(df_production):,} records -> {production_path}")

    # Machine master
    df_machines = generate_machine_master()
    machines_path = os.path.join(OUTPUT_DIR, "machines.csv")
    df_machines.to_csv(machines_path, index=False)
    print(f"  Machines: {len(df_machines)} records -> {machines_path}")

    # Product master
    df_products = generate_product_master()
    products_path = os.path.join(OUTPUT_DIR, "products.csv")
    df_products.to_csv(products_path, index=False)
    print(f"  Products: {len(df_products)} records -> {products_path}")

    # Summary statistics
    print(f"\n--- Summary ---")
    print(f"  Average OEE: {df_production['oee_pct'].mean():.1f}%")
    print(f"  Average Yield: {df_production['yield_rate'].mean():.1f}%")
    print(f"  Total Parts Produced: {df_production['total_parts'].sum():,}")
    print(f"  Total Defective: {df_production['defective_parts'].sum():,}")
    print(f"  Date Range: {df_production['date'].min()} to {df_production['date'].max()}")
    print("Done!")


if __name__ == "__main__":
    main()
