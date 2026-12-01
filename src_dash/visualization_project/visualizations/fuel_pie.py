import plotly.express as px
import plotly.graph_objects as go

from src_dash.visualization_project.visualizations.fuel_colors import (FUEL_COLORS)


def create_fuel_pie(data):

    if data is None or data.empty:
        return go.Figure()

    # Count power plants by primary fuel
    fuel_counts = (
        data["primary_fuel"]
        .fillna("Unknown")
        .value_counts()
        .reset_index()
    )

    fuel_counts.columns = [
        "primary_fuel",
        "count"
    ]

    fig = px.pie(
        fuel_counts,
        names="primary_fuel",
        values="count",
        hole=0.45,
        color="primary_fuel",
        color_discrete_map=FUEL_COLORS
    )

    fig.update_traces(
        textposition="inside",
        textinfo="percent",
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Power plants: %{value:,}<br>"
            "Share: %{percent}"
            "<extra></extra>"
        )
    )

    fig.update_layout(
        margin=dict(
            l=20,
            r=20,
            t=20,
            b=20
        ),
        showlegend=True,
        legend=dict(
            orientation="v",
            x=1,
            y=0.5
        ),
        paper_bgcolor="white"
    )

    return fig