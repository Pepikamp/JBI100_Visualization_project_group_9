import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src_dash.visualization_project.visualizations.fuel_colors import (
    FUEL_COLORS,
)


# --------------------------------------------------
# HELPER: EMPTY SCATTERPLOT
# --------------------------------------------------

def create_empty_scatterplot(message, total_plants=0):

    fig = go.Figure()

    fig.add_annotation(
        text=(
            "<b>No usable reported generation data</b>"
            "<br><br>"
            f"{message}"
            "<br><br>"
            f"0 of {total_plants:,} power plants displayed"
        ),
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        align="center",
        font=dict(
            family="Arial",
            size=13,
            color="#64748b",
        ),
    )

    fig.update_xaxes(
        visible=False,
        fixedrange=True,
    )

    fig.update_yaxes(
        visible=False,
        fixedrange=True,
    )

    fig.update_layout(
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin=dict(
            l=20,
            r=20,
            t=20,
            b=20,
        ),
        showlegend=False,
        dragmode=False,
    )

    return fig


# --------------------------------------------------
# CREATE SCATTERPLOT
# --------------------------------------------------

def create_scatterplot(data, selected_fuel=None):

    # --------------------------------------------------
    # HANDLE EMPTY DATA
    # --------------------------------------------------

    if data is None or data.empty:

        return create_empty_scatterplot(
            "No power plants match the current selection."
        )

    valid_data = data.copy()

    valid_data.columns = valid_data.columns.str.strip()

    total_plants = len(valid_data)

    # --------------------------------------------------
    # IDENTIFY AVAILABLE GENERATION COLUMNS
    # --------------------------------------------------

    generation_columns = [
        f"generation_gwh_{year}"
        for year in range(2013, 2020)
        if f"generation_gwh_{year}" in valid_data.columns
    ]

    if not generation_columns:

        return create_empty_scatterplot(
            "No reported annual generation columns are available.",
            total_plants,
        )

    # --------------------------------------------------
    # PREPARE CAPACITY AND FUEL DATA
    # --------------------------------------------------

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

    # --------------------------------------------------
    # PREPARE REPORTED GENERATION DATA
    # --------------------------------------------------

    generation = valid_data[generation_columns].apply(
        pd.to_numeric,
        errors="coerce",
    )

    # Remove invalid and negative generation values.
    # Genuine zero generation values are retained.

    generation = generation.where(
        np.isfinite(generation)
        & (generation >= 0)
    )

    # --------------------------------------------------
    # CALCULATE MEAN ANNUAL GENERATION
    # --------------------------------------------------

    valid_data["mean_generation_gwh"] = (
        generation.mean(axis=1)
    )

    valid_data["reporting_year_count"] = (
        generation.count(axis=1)
    )

    # --------------------------------------------------
    # IDENTIFY ACTUAL REPORTING YEARS
    # --------------------------------------------------

    reporting_years = [
        column.replace("generation_gwh_", "")
        for column in generation_columns
    ]

    valid_data["reporting_years"] = [

        ", ".join(
            year
            for year, available in zip(
                reporting_years,
                row,
            )
            if available
        )

        for row in generation.notna().to_numpy()

    ]

    # --------------------------------------------------
    # FILTER INVALID VALUES
    # --------------------------------------------------

    # Logarithmic axes require positive values.

    valid_data = valid_data[
        (valid_data["capacity_mw"] > 0)
        & (valid_data["mean_generation_gwh"] > 0)
        & np.isfinite(valid_data["capacity_mw"])
        & np.isfinite(valid_data["mean_generation_gwh"])
    ].copy()

    if valid_data.empty:

        return create_empty_scatterplot(
            (
                "The selected countries have no usable "
                "reported generation data<br>"
                "between 2013 and 2019."
            ),
            total_plants,
        )

    # --------------------------------------------------
    # CALCULATE APPROXIMATE CAPACITY FACTOR
    # --------------------------------------------------

    # Capacity is measured in MW.
    # Generation is measured in GWh.
    #
    # 8760 hours / 1000 = 8.76
    #
    # The recorded installed capacity may not correspond
    # exactly to every reporting year. Therefore, the
    # calculated capacity factor is approximate.

    valid_data["capacity_factor"] = (

        valid_data["mean_generation_gwh"]

        / (
            valid_data["capacity_mw"]
            * 8.76
        )

        * 100

    )

    # --------------------------------------------------
    # CALCULATE DATA COVERAGE
    # --------------------------------------------------

    plotted_plants = len(valid_data)

    coverage = (
        plotted_plants / total_plants * 100
    )

    represented_countries = (
        valid_data["country"].nunique()
    )

    # --------------------------------------------------
    # CALCULATE AXIS RANGES
    # --------------------------------------------------

    x_min = (
        np.log10(
            valid_data["capacity_mw"].min()
        )
        - 0.15
    )

    x_max = (
        np.log10(
            valid_data["capacity_mw"].max()
        )
        + 0.15
    )

    y_min = (
        np.log10(
            valid_data["mean_generation_gwh"].min()
        )
        - 0.15
    )

    y_max = (
        np.log10(
            valid_data["mean_generation_gwh"].max()
        )
        + 0.15
    )

    fig = go.Figure()

    # --------------------------------------------------
    # CAPACITY FACTOR REFERENCE LINES
    # --------------------------------------------------

    reference_factors = [
        (0.10, "10% CF"),
        (0.50, "50% CF"),
        (1.00, "100% CF"),
    ]

    for factor, label in reference_factors:

        multiplier = 8.76 * factor

        # Restrict the reference line to the visible
        # plotting area.

        line_start = max(
            10 ** x_min,
            (10 ** y_min) / multiplier,
        )

        line_end = min(
            10 ** x_max,
            (10 ** y_max) / multiplier,
        )

        if line_start >= line_end:
            continue

        capacity_range = np.array([
            line_start,
            line_end,
        ])

        generation_range = (
            capacity_range * multiplier
        )

        fig.add_trace(

            go.Scatter(

                x=capacity_range,
                y=generation_range,

                mode="lines",

                name=label,

                line=dict(
                    color="#94a3b8",
                    width=1.2,
                    dash="dash",
                ),

                hoverinfo="skip",

                showlegend=False,

            )

        )

        # Position labels slightly inside the plot.

        label_x = line_end / (10 ** 0.08)

        if label_x > line_start:

            label_y = label_x * multiplier

            fig.add_annotation(

                x=np.log10(label_x),
                y=np.log10(label_y),

                xref="x",
                yref="y",

                text=label,

                showarrow=False,

                xanchor="right",
                yanchor="bottom",

                font=dict(
                    size=10,
                    color="#64748b",
                ),

                bgcolor="rgba(255,255,255,0.8)",

            )

    # --------------------------------------------------
    # DETERMINE FUEL DRAWING ORDER
    # --------------------------------------------------

    fuel_types = sorted(
        valid_data["primary_fuel"].unique()
    )

    # Draw selected fuel last, above other points.

    if selected_fuel in fuel_types:

        fuel_types.remove(selected_fuel)

        fuel_types.append(selected_fuel)

    # --------------------------------------------------
    # CREATE SCATTER TRACES
    # --------------------------------------------------

    for fuel in fuel_types:

        fuel_data = valid_data[
            valid_data["primary_fuel"] == fuel
        ]

        color = FUEL_COLORS.get(
            fuel,
            "#94A3B8",
        )

        # ----------------------------------------------
        # SELECTION HIGHLIGHTING
        # ----------------------------------------------

        if selected_fuel is None:

            marker_opacity = 0.50
            marker_size = 5

        elif selected_fuel == fuel:

            marker_opacity = 0.90
            marker_size = 6

        else:

            marker_opacity = 0.08
            marker_size = 4

        # ----------------------------------------------
        # PREPARE HOVER DATA
        # ----------------------------------------------

        custom_data = fuel_data[
            [
                "name",
                "country",
                "primary_fuel",
                "capacity_factor",
                "reporting_year_count",
                "reporting_years",
            ]
        ].to_numpy(dtype=object)

        # ----------------------------------------------
        # ADD SCATTER TRACE
        # ----------------------------------------------

        fig.add_trace(

            go.Scattergl(

                x=fuel_data["capacity_mw"],

                y=fuel_data["mean_generation_gwh"],

                mode="markers",

                name=fuel,

                customdata=custom_data,

                marker=dict(

                    color=color,

                    size=marker_size,

                    opacity=marker_opacity,

                    line=dict(
                        width=0,
                    ),

                ),

                hovertemplate=(

                    "<b>%{customdata[0]}</b>"

                    "<br>Country: %{customdata[1]}"

                    "<br>Fuel: %{customdata[2]}"

                    "<br><br>"

                    "Installed capacity: %{x:,.2f} MW"

                    "<br>Mean annual generation: "
                    "%{y:,.2f} GWh"

                    "<br>Approx. capacity factor: "
                    "%{customdata[3]:.1f}%"

                    "<br><br>"

                    "Reporting years: %{customdata[4]} of 7"

                    "<br>Years: %{customdata[5]}"

                    "<extra></extra>"

                ),

                showlegend=False,

            )

        )

    # --------------------------------------------------
    # X AXIS
    # --------------------------------------------------

    fig.update_xaxes(

        title="Installed capacity (MW)",

        type="log",

        range=[x_min, x_max],

        showgrid=True,

        gridcolor="#e5e7eb",

        zeroline=False,

        showline=True,

        linecolor="#cbd5e1",

        tickfont=dict(
            size=11,
        ),

        automargin=True,

    )

    # --------------------------------------------------
    # Y AXIS
    # --------------------------------------------------

    fig.update_yaxes(

        title="Mean annual generation (GWh)",

        type="log",

        range=[y_min, y_max],

        showgrid=True,

        gridcolor="#e5e7eb",

        zeroline=False,

        showline=True,

        linecolor="#cbd5e1",

        tickfont=dict(
            size=11,
        ),

        automargin=True,

    )

    # --------------------------------------------------
    # DATA COVERAGE ANNOTATION
    # --------------------------------------------------

    fig.add_annotation(

        text=(

            f"<b>{plotted_plants:,} / "
            f"{total_plants:,} plants</b>"

            f" ({coverage:.1f}%)"

            f" · {represented_countries} countries"

        ),

        x=0,

        y=1.13,

        xref="paper",

        yref="paper",

        xanchor="left",

        yanchor="bottom",

        showarrow=False,

        font=dict(
            size=11,
            color="#64748b",
        ),

    )

    # --------------------------------------------------
    # REPORTING PERIOD ANNOTATION
    # --------------------------------------------------

    fig.add_annotation(

        text=(
            "2013–2019 · Reported generation only"
            " · Logarithmic axes"
        ),

        x=0,

        y=1.05,

        xref="paper",

        yref="paper",

        xanchor="left",

        yanchor="bottom",

        showarrow=False,

        font=dict(
            size=10,
            color="#94a3b8",
        ),

    )

    # --------------------------------------------------
    # FIGURE LAYOUT
    # --------------------------------------------------

    fig.update_layout(

        margin=dict(
            l=65,
            r=25,
            t=65,
            b=55,
        ),

        paper_bgcolor="white",

        plot_bgcolor="white",

        font=dict(
            family="Arial",
            size=12,
            color="#334155",
        ),

        hovermode="closest",

        clickmode="event",

        dragmode="pan",

        showlegend=False,

        hoverlabel=dict(
            bgcolor="#1e293b",
            font_color="#ffffff",
            font_size=12,
        ),

    )

    return fig