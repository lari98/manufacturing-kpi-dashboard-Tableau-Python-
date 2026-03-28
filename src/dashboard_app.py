"""
Manufacturing KPI Dashboard - Interactive Web Application
Built with Plotly Dash for real-time manufacturing analytics visualization.
Run: python dashboard_app.py → Open http://localhost:8050
"""

import dash
from dash import dcc, html, dash_table, callback, Input, Output
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
_DEFAULT_DB_DIR = os.path.join(BASE_DIR, "data", "processed")
DB_PATH = os.path.join(os.environ.get("MFG_DB_DIR", _DEFAULT_DB_DIR), "manufacturing.db")

# --- Theme Colors (Industrie 4.0 inspired) ---
COLORS = {
    "primary": "#1B3A5C",
    "secondary": "#2C7BE5",
    "success": "#00D97E",
    "warning": "#F6C343",
    "danger": "#E63757",
    "dark": "#12263F",
    "light": "#F9FBFD",
    "oee_good": "#00D97E",
    "oee_ok": "#F6C343",
    "oee_bad": "#E63757",
}


def load_data():
    """Load processed data from SQLite."""
    conn = sqlite3.connect(DB_PATH)
    production = pd.read_sql("SELECT * FROM production_enriched", conn)
    production["date"] = pd.to_datetime(production["date"])
    conn.close()
    return production


def create_kpi_card(title, value, suffix="", color=COLORS["primary"], icon=""):
    """Create a styled KPI card."""
    return dbc.Card(
        dbc.CardBody([
            html.H6(title, className="text-muted mb-1", style={"fontSize": "0.8rem"}),
            html.H3(
                f"{icon} {value}{suffix}",
                className="mb-0 fw-bold",
                style={"color": color}
            ),
        ]),
        className="shadow-sm border-0",
        style={"borderLeft": f"4px solid {color}", "borderRadius": "8px"}
    )


# --- Initialize App ---
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY],
    title="Manufacturing KPI Dashboard"
)

df = load_data()

# Precompute values
total_parts = df["total_parts"].sum()
good_parts = df["good_parts"].sum()
avg_oee = df["oee_pct"].mean()
yield_rate = good_parts / total_parts * 100
avg_downtime = df["unplanned_downtime_min"].mean()
total_energy = df["energy_kwh"].sum()

machine_list = sorted(df["machine_id"].unique())
shift_list = sorted(df["shift_name"].unique())
product_list = sorted(df["product_name"].unique())

# --- Layout ---
app.layout = dbc.Container([
    # Header
    dbc.Row([
        dbc.Col([
            html.H2("Manufacturing KPI Dashboard", className="fw-bold mb-0",
                     style={"color": COLORS["dark"]}),
            html.P("Automotive Parts Production Analytics | Industrie 4.0",
                   className="text-muted mb-0"),
        ], width=8),
        dbc.Col([
            html.P(f"Data: {df['date'].min().strftime('%b %Y')} - {df['date'].max().strftime('%b %Y')}",
                  className="text-end text-muted mt-2"),
        ], width=4),
    ], className="my-3 py-3 border-bottom"),

    # Filters
    dbc.Row([
        dbc.Col([
            html.Label("Machine", className="fw-bold small"),
            dcc.Dropdown(
                id="filter-machine",
                options=[{"label": "All Machines", "value": "ALL"}] +
                        [{"label": m, "value": m} for m in machine_list],
                value="ALL",
                clearable=False,
            ),
        ], width=3),
        dbc.Col([
            html.Label("Shift", className="fw-bold small"),
            dcc.Dropdown(
                id="filter-shift",
                options=[{"label": "All Shifts", "value": "ALL"}] +
                        [{"label": s, "value": s} for s in shift_list],
                value="ALL",
                clearable=False,
            ),
        ], width=3),
        dbc.Col([
            html.Label("Product", className="fw-bold small"),
            dcc.Dropdown(
                id="filter-product",
                options=[{"label": "All Products", "value": "ALL"}] +
                        [{"label": p, "value": p} for p in product_list],
                value="ALL",
                clearable=False,
            ),
        ], width=3),
        dbc.Col([
            html.Label("Date Range", className="fw-bold small"),
            dcc.DatePickerRange(
                id="filter-dates",
                start_date=df["date"].min(),
                end_date=df["date"].max(),
                display_format="DD.MM.YYYY",
            ),
        ], width=3),
    ], className="mb-4 p-3 bg-light rounded"),

    # KPI Cards Row
    dbc.Row(id="kpi-cards", className="mb-4"),

    # Charts Row 1: OEE Trend + Machine Comparison
    dbc.Row([
        dbc.Col([
            dbc.Card(dbc.CardBody([
                html.H5("OEE Trend", className="fw-bold"),
                dcc.Graph(id="oee-trend-chart"),
            ]), className="shadow-sm border-0")
        ], width=8),
        dbc.Col([
            dbc.Card(dbc.CardBody([
                html.H5("OEE by Machine", className="fw-bold"),
                dcc.Graph(id="machine-oee-chart"),
            ]), className="shadow-sm border-0")
        ], width=4),
    ], className="mb-4"),

    # Charts Row 2: Shift Analysis + Defect Pareto
    dbc.Row([
        dbc.Col([
            dbc.Card(dbc.CardBody([
                html.H5("Shift Performance Comparison", className="fw-bold"),
                dcc.Graph(id="shift-chart"),
            ]), className="shadow-sm border-0")
        ], width=6),
        dbc.Col([
            dbc.Card(dbc.CardBody([
                html.H5("Defect Pareto Analysis", className="fw-bold"),
                dcc.Graph(id="defect-chart"),
            ]), className="shadow-sm border-0")
        ], width=6),
    ], className="mb-4"),

    # Charts Row 3: Production Volume + Energy
    dbc.Row([
        dbc.Col([
            dbc.Card(dbc.CardBody([
                html.H5("Daily Production Volume", className="fw-bold"),
                dcc.Graph(id="production-volume-chart"),
            ]), className="shadow-sm border-0")
        ], width=7),
        dbc.Col([
            dbc.Card(dbc.CardBody([
                html.H5("Energy Efficiency", className="fw-bold"),
                dcc.Graph(id="energy-chart"),
            ]), className="shadow-sm border-0")
        ], width=5),
    ], className="mb-4"),

    # Footer
    html.Footer([
        html.Hr(),
        html.P("Manufacturing KPI Dashboard | Built by Muhammad Umer Lari | Python + Plotly Dash",
               className="text-center text-muted small"),
    ]),

], fluid=True, style={"backgroundColor": COLORS["light"]})


# --- Callbacks ---
def filter_data(machine, shift, product, start_date, end_date):
    """Apply filters to dataset."""
    filtered = df.copy()
    if machine != "ALL":
        filtered = filtered[filtered["machine_id"] == machine]
    if shift != "ALL":
        filtered = filtered[filtered["shift_name"] == shift]
    if product != "ALL":
        filtered = filtered[filtered["product_name"] == product]
    if start_date:
        filtered = filtered[filtered["date"] >= pd.Timestamp(start_date)]
    if end_date:
        filtered = filtered[filtered["date"] <= pd.Timestamp(end_date)]
    return filtered


@callback(
    Output("kpi-cards", "children"),
    Input("filter-machine", "value"),
    Input("filter-shift", "value"),
    Input("filter-product", "value"),
    Input("filter-dates", "start_date"),
    Input("filter-dates", "end_date"),
)
def update_kpi_cards(machine, shift, product, start_date, end_date):
    fdf = filter_data(machine, shift, product, start_date, end_date)
    if len(fdf) == 0:
        return [dbc.Col(html.P("No data for selected filters"), width=12)]

    oee = fdf["oee_pct"].mean()
    oee_color = COLORS["success"] if oee >= 85 else COLORS["warning"] if oee >= 60 else COLORS["danger"]
    yd = fdf["good_parts"].sum() / fdf["total_parts"].sum() * 100
    dt = fdf["unplanned_downtime_min"].mean()

    return [
        dbc.Col(create_kpi_card("Overall OEE", f"{oee:.1f}", "%", oee_color), width=2),
        dbc.Col(create_kpi_card("Yield Rate", f"{yd:.1f}", "%", COLORS["success"]), width=2),
        dbc.Col(create_kpi_card("Total Parts", f"{fdf['total_parts'].sum():,}", "", COLORS["primary"]), width=2),
        dbc.Col(create_kpi_card("Defective", f"{fdf['defective_parts'].sum():,}", "", COLORS["danger"]), width=2),
        dbc.Col(create_kpi_card("Avg Downtime", f"{dt:.0f}", " min", COLORS["warning"]), width=2),
        dbc.Col(create_kpi_card("Energy", f"{fdf['energy_kwh'].sum():,.0f}", " kWh", COLORS["secondary"]), width=2),
    ]


@callback(
    Output("oee-trend-chart", "figure"),
    Input("filter-machine", "value"),
    Input("filter-shift", "value"),
    Input("filter-product", "value"),
    Input("filter-dates", "start_date"),
    Input("filter-dates", "end_date"),
)
def update_oee_trend(machine, shift, product, start_date, end_date):
    fdf = filter_data(machine, shift, product, start_date, end_date)
    weekly = fdf.set_index("date").resample("W").agg(
        oee=("oee_pct", "mean"),
        parts=("total_parts", "sum"),
    ).reset_index()

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(x=weekly["date"], y=weekly["oee"], mode="lines+markers",
                   name="OEE %", line=dict(color=COLORS["secondary"], width=2)),
        secondary_y=False,
    )
    fig.add_trace(
        go.Bar(x=weekly["date"], y=weekly["parts"], name="Parts Produced",
               marker_color=COLORS["primary"], opacity=0.3),
        secondary_y=True,
    )
    fig.add_hline(y=85, line_dash="dash", line_color=COLORS["success"],
                  annotation_text="Target: 85%", secondary_y=False)
    fig.update_layout(
        margin=dict(l=20, r=20, t=10, b=20),
        height=350,
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        plot_bgcolor="white",
    )
    fig.update_yaxes(title_text="OEE %", secondary_y=False, range=[40, 100])
    fig.update_yaxes(title_text="Parts", secondary_y=True)
    return fig


@callback(
    Output("machine-oee-chart", "figure"),
    Input("filter-shift", "value"),
    Input("filter-product", "value"),
    Input("filter-dates", "start_date"),
    Input("filter-dates", "end_date"),
)
def update_machine_chart(shift, product, start_date, end_date):
    fdf = filter_data("ALL", shift, product, start_date, end_date)
    machine_oee = fdf.groupby("machine_id")["oee_pct"].mean().reset_index()
    machine_oee = machine_oee.sort_values("oee_pct", ascending=True)
    colors = [COLORS["success"] if v >= 85 else COLORS["warning"] if v >= 60 else COLORS["danger"]
              for v in machine_oee["oee_pct"]]

    fig = go.Figure(go.Bar(
        x=machine_oee["oee_pct"], y=machine_oee["machine_id"],
        orientation="h", marker_color=colors,
        text=machine_oee["oee_pct"].round(1), textposition="auto",
    ))
    fig.update_layout(
        margin=dict(l=20, r=20, t=10, b=20), height=350,
        xaxis_title="OEE %", plot_bgcolor="white",
    )
    return fig


@callback(
    Output("shift-chart", "figure"),
    Input("filter-machine", "value"),
    Input("filter-product", "value"),
    Input("filter-dates", "start_date"),
    Input("filter-dates", "end_date"),
)
def update_shift_chart(machine, product, start_date, end_date):
    fdf = filter_data(machine, "ALL", product, start_date, end_date)
    shift_data = fdf.groupby("shift_name").agg(
        oee=("oee_pct", "mean"),
        yield_rate=("yield_rate", "mean"),
        parts=("total_parts", "mean"),
    ).reset_index()

    fig = go.Figure()
    fig.add_trace(go.Bar(name="OEE %", x=shift_data["shift_name"], y=shift_data["oee"],
                         marker_color=COLORS["secondary"]))
    fig.add_trace(go.Bar(name="Yield %", x=shift_data["shift_name"], y=shift_data["yield_rate"],
                         marker_color=COLORS["success"]))
    fig.update_layout(
        barmode="group", margin=dict(l=20, r=20, t=10, b=20),
        height=350, plot_bgcolor="white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    return fig


@callback(
    Output("defect-chart", "figure"),
    Input("filter-machine", "value"),
    Input("filter-shift", "value"),
    Input("filter-product", "value"),
    Input("filter-dates", "start_date"),
    Input("filter-dates", "end_date"),
)
def update_defect_chart(machine, shift, product, start_date, end_date):
    fdf = filter_data(machine, shift, product, start_date, end_date)
    fdf_with_defects = fdf[fdf["defect_breakdown"].notna() & (fdf["defect_breakdown"] != "")]
    all_defects = {}
    for _, row in fdf_with_defects.iterrows():
        try:
            breakdown = eval(row["defect_breakdown"])
            for dtype, count in breakdown.items():
                all_defects[dtype] = all_defects.get(dtype, 0) + count
        except:
            continue

    if not all_defects:
        fig = go.Figure()
        fig.update_layout(annotations=[dict(text="No defect data", showarrow=False)])
        return fig

    pareto = pd.DataFrame([(k, v) for k, v in all_defects.items()],
                          columns=["type", "count"]).sort_values("count", ascending=False)
    pareto["cumulative_pct"] = pareto["count"].cumsum() / pareto["count"].sum() * 100

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(x=pareto["type"], y=pareto["count"], name="Count",
               marker_color=COLORS["danger"]),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=pareto["type"], y=pareto["cumulative_pct"], name="Cumulative %",
                   mode="lines+markers", line=dict(color=COLORS["dark"], width=2)),
        secondary_y=True,
    )
    fig.update_layout(
        margin=dict(l=20, r=20, t=10, b=60), height=350, plot_bgcolor="white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    fig.update_yaxes(title_text="Count", secondary_y=False)
    fig.update_yaxes(title_text="Cumulative %", secondary_y=True, range=[0, 105])
    return fig


@callback(
    Output("production-volume-chart", "figure"),
    Input("filter-machine", "value"),
    Input("filter-shift", "value"),
    Input("filter-product", "value"),
    Input("filter-dates", "start_date"),
    Input("filter-dates", "end_date"),
)
def update_production_chart(machine, shift, product, start_date, end_date):
    fdf = filter_data(machine, shift, product, start_date, end_date)
    daily = fdf.groupby("date").agg(
        good=("good_parts", "sum"),
        defective=("defective_parts", "sum"),
    ).reset_index()

    fig = go.Figure()
    fig.add_trace(go.Bar(x=daily["date"], y=daily["good"], name="Good Parts",
                         marker_color=COLORS["success"]))
    fig.add_trace(go.Bar(x=daily["date"], y=daily["defective"], name="Defective",
                         marker_color=COLORS["danger"]))
    fig.update_layout(
        barmode="stack", margin=dict(l=20, r=20, t=10, b=20),
        height=350, plot_bgcolor="white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    return fig


@callback(
    Output("energy-chart", "figure"),
    Input("filter-machine", "value"),
    Input("filter-shift", "value"),
    Input("filter-product", "value"),
    Input("filter-dates", "start_date"),
    Input("filter-dates", "end_date"),
)
def update_energy_chart(machine, shift, product, start_date, end_date):
    fdf = filter_data(machine, shift, product, start_date, end_date)
    energy = fdf.groupby("machine_id").agg(
        total_kwh=("energy_kwh", "sum"),
        total_parts=("total_parts", "sum"),
    ).reset_index()
    energy["kwh_per_part"] = energy["total_kwh"] / energy["total_parts"]
    energy = energy.sort_values("kwh_per_part", ascending=True)

    fig = go.Figure(go.Bar(
        x=energy["kwh_per_part"], y=energy["machine_id"],
        orientation="h", marker_color=COLORS["warning"],
        text=energy["kwh_per_part"].round(3), textposition="auto",
    ))
    fig.update_layout(
        margin=dict(l=20, r=20, t=10, b=20), height=350,
        xaxis_title="kWh per Part", plot_bgcolor="white",
    )
    return fig


if __name__ == "__main__":
    print("Starting Manufacturing KPI Dashboard...")
    print("Open http://localhost:8050 in your browser")
    app.run(debug=True, port=8050)
