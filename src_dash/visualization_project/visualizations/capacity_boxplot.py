import pandas as pd
import plotly.graph_objects as go

from src_dash.visualization_project.visualizations.fuel_colors import (
    FUEL_COLORS,
)


def create_capacity_boxplot(data, selected_fuel=None):

    fig = go.Figure()

    # --------------------------------------------------
    # HANDLE EMPTY DATA
    # --------------------------------------------------

    if data is None or data.empty:

        fig.add_annotation(
            text="No power plants available",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
        )

        return fig

    # --------------------------------------------------
    # PREPARE DATA
    # --------------------------------------------------

    valid_data = data.copy()

    valid_data["capacity_mw"] = pd.to_numeric(
        valid_data["capacity_mw"],
        errors="coerce",
    )

    valid_data["primary_fuel"] = (
        valid_data["primary_fuel"]
        .astype("string")
        .str.strip()
        .fillna("Unknown")
    )

    valid_data = valid_data.dropna(
        subset=["capacity_mw"]
    )

    # Logarithmic axes require positive values
    valid_data = valid_data[
        (valid_data["capacity_mw"] > 0)
        & (valid_data["capacity_mw"] < float("inf"))
    ]

    if valid_data.empty:

        fig.add_annotation(
            text="No valid capacity data available",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
        )

        return fig

    # --------------------------------------------------
    # SORT FUELS BY MEDIAN CAPACITY
    # --------------------------------------------------

    fuel_order = (
        valid_data
        .groupby("primary_fuel")["capacity_mw"]
        .median()
        .sort_values(ascending=False)
        .index
        .tolist()
    )

    # --------------------------------------------------
    # CREATE BOXPLOTS
    # --------------------------------------------------

    for fuel in fuel_order:

        fuel_data = valid_data[
            valid_data["primary_fuel"] == fuel
        ]

        color = FUEL_COLORS.get(
            fuel,
            "#94A3B8",
        )

        # Highlight the selected fuel
        opacity = (
            1.0
            if selected_fuel is None
            or selected_fuel == fuel
            else 0.25
        )

        fig.add_trace(

            go.Box(

                x=fuel_data["capacity_mw"],

                y=[fuel] * len(fuel_data),

                name=fuel,

                orientation="h",

                marker=dict(
                    color=color,
                    size=3,
                    opacity=0.6,
                ),

                line=dict(
                    color=color,
                    width=1.5,
                ),

                opacity=opacity,

                boxpoints="outliers",

                whiskerwidth=0.6,

                quartilemethod="linear",

                showlegend=False,

                hoverinfo="all",

            )

        )

    # --------------------------------------------------
    # CONFIGURE AXES
    # --------------------------------------------------

    fig.update_xaxes(

        title="Installed capacity (MW)",

        type="log",

        showgrid=True,

        gridcolor="#e5e7eb",

        zeroline=False,

        fixedrange=True,

        tickfont=dict(size=11),

    )

    fig.update_yaxes(

        title=None,

        categoryorder="array",

        categoryarray=fuel_order,

        autorange="reversed",

        showgrid=False,

        fixedrange=True,

        automargin=True,

        tickfont=dict(size=11),

    )

    # --------------------------------------------------
    # FIGURE LAYOUT
    # --------------------------------------------------

    fig.update_layout(

        margin=dict(
            l=15,
            r=20,
            t=10,
            b=45,
        ),

        paper_bgcolor="white",

        plot_bgcolor="white",

        font=dict(
            family="Arial",
            size=12,
            color="#334155",
        ),

        showlegend=False,

        boxgap=0.35,

        hovermode="closest",

        clickmode="event",

        dragmode=False,

    )

    return fig