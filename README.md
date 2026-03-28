# Manufacturing KPI Dashboard

## Overview
An end-to-end manufacturing analytics solution that tracks key performance indicators (KPIs) for a simulated automotive parts production facility. The project demonstrates data engineering, ETL processing, and interactive dashboard development — skills directly applicable to the German manufacturing sector (Industrie 4.0).

## Key Features
- **Automated ETL Pipeline**: Python-based data ingestion and transformation from multiple production data sources
- **KPI Calculation Engine**: OEE (Overall Equipment Effectiveness), yield rates, cycle times, downtime analysis
- **Interactive Dashboard**: Plotly Dash web application with real-time filtering and drill-down capabilities
- **Tableau-Ready Exports**: Pre-processed datasets optimized for Tableau Desktop/Server visualization
- **Automated Reporting**: Scheduled PDF report generation with trend analysis

## Tech Stack
- **Python 3.10+** — pandas, numpy, plotly, dash
- **SQL** — SQLite for local data warehouse
- **Tableau** — Dashboard design (TWB/TWBX compatible exports)
- **Docker** — Containerized deployment (optional)

## Project Structure
```
manufacturing-kpi-dashboard/
├── data/
│   ├── raw/                    # Simulated production data (CSV)
│   └── processed/              # Transformed analytics-ready data
├── src/
│   ├── generate_data.py        # Realistic manufacturing data generator
│   ├── etl_pipeline.py         # Extract-Transform-Load processing
│   ├── kpi_calculator.py       # OEE, yield, cycle time calculations
│   ├── dashboard_app.py        # Plotly Dash interactive dashboard
│   └── export_tableau.py       # Tableau-compatible data exports
├── output/
│   └── tableau_export.csv      # Ready for Tableau import
├── requirements.txt
└── README.md
```

## KPIs Tracked
| KPI | Description | Target |
|-----|-------------|--------|
| OEE | Overall Equipment Effectiveness | > 85% |
| Yield Rate | Good parts / Total parts produced | > 98% |
| Cycle Time | Average time per production unit | < 45 sec |
| Downtime % | Unplanned downtime / Total time | < 5% |
| Scrap Rate | Defective parts / Total parts | < 2% |
| MTBF | Mean Time Between Failures | > 200 hrs |

## Quick Start
```bash
# Install dependencies
pip install -r requirements.txt

# Generate sample manufacturing data
python src/generate_data.py

# Run ETL pipeline
python src/etl_pipeline.py

# Launch interactive dashboard
python src/dashboard_app.py
# Open http://localhost:8050

# Export for Tableau
python src/export_tableau.py
```

## Dashboard Preview
The Dash application provides:
- Production overview with daily/weekly/monthly aggregation
- Machine-level performance comparison
- Shift analysis (Frühschicht / Spätschicht / Nachtschicht)
- Defect Pareto analysis
- Trend lines with anomaly detection

## Data Model
The solution uses a star schema with:
- **Fact table**: `production_runs` (timestamps, quantities, quality metrics)
- **Dimension tables**: `machines`, `products`, `shifts`, `defect_types`

## Relevance to DACH Market
This project demonstrates competencies valued by German manufacturers:
- Industrie 4.0 data analytics
- OEE optimization (a standard KPI in German manufacturing)
- Shift-based analysis (Schichtanalyse)
- Quality management (Qualitätsmanagement) metrics
- Dashboard development for production managers

## Author
Muhammad Umer Lari — Data Analyst | Analytics Engineer
