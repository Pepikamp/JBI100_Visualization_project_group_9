import plotly.express as px
import plotly.graph_objects as go

from src_dash.visualization_project.visualizations.fuel_colors import (
    FUEL_COLORS,
)


def create_fuel_bar(data, selected_fuel=None):

    # --------------------------------------------------
    # HANDLE EMPTY DATA
    # --------------------------------------------------

    if data is None or data.empty:

        fig = go.Figure()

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
    # CALCULATE FUEL DISTRIBUTION
    # --------------------------------------------------

    fuel_counts = (
        data["primary_fuel"]
        .fillna("Unknown")
        .value_counts()
        .reset_index()
    )

    fuel_counts.columns = [
        "primary_fuel",
        "count",
    ]

    fuel_counts["percentage"] = (
        fuel_counts["count"]
        / fuel_counts["count"].sum()
        * 100
    )

    fuel_counts = fuel_counts.sort_values(
        "count",
        ascending=False,
    )

    # --------------------------------------------------
    # CREATE HORIZONTAL BAR CHART
    # --------------------------------------------------

    fig = px.bar(
        fuel_counts,
        x="count",
        y="primary_fuel",
        color="primary_fuel",
        orientation="h",
        color_discrete_map=FUEL_COLORS,
        custom_data=[
            "primary_fuel",
            "percentage",
        ],
    )

    # --------------------------------------------------
    # HOVER INFORMATION
    # --------------------------------------------------

    fig.update_traces(
        hovertemplate=(
            "<b>%{customdata[0]}</b>"
            "<br>Power plants: %{x:,}"
            "<br>Share: %{customdata[1]:.2f}%"
            "<extra></extra>"
        ),
    )

    # --------------------------------------------------
    # HIGHLIGHT SELECTED FUEL
    # --------------------------------------------------

    for trace in fig.data:

        if selected_fuel is None:

            trace.marker.opacity = 1

        elif trace.name == selected_fuel:

            trace.marker.opacity = 1

        else:

            trace.marker.opacity = 0.25

    # --------------------------------------------------
    # AXIS CONFIGURATION
    # --------------------------------------------------

    fig.update_yaxes(
        title=None,
        categoryorder="array",
        categoryarray=fuel_counts[
            "primary_fuel"
        ].tolist(),
        autorange="reversed",
        tickfont=dict(size=11),
        showgrid=False,
        fixedrange=True,
        automargin=True,
    )

    fig.update_xaxes(
        title="Number of power plants",
        tickformat=",d",
        rangemode="tozero",
        showgrid=True,
        gridcolor="#e5e7eb",
        zeroline=False,
        fixedrange=True,
    )

    # --------------------------------------------------
    # FIGURE LAYOUT
    # --------------------------------------------------

    fig.update_layout(
        showlegend=False,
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
        bargap=0.25,
        hovermode="closest",
        clickmode="event",
        dragmode=False,
    )

    return fig