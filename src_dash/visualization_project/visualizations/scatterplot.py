import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def create_scatterplot(data):

    # Handle missing dataset
    if data is None or data.empty:
        return go.Figure().update_layout(
            title="Capacity vs generation (dataset not loaded)"
        )

    # Find available generation column
    y_candidates = [
        "estimated_generation_gwh_2017",
        "generation_gwh_2017",
        "generation_gwh_2016"
    ]

    y = next(
        (column for column in y_candidates if column in data.columns),
        None
    )

    # Check required columns
    if "capacity_mw" not in data.columns or y is None:
        return go.Figure().update_layout(
            title="Required capacity/generation columns not found"
        )

    # Copy data to avoid modifying original DataFrame
    valid = data.copy()

    # Convert numerical columns
    valid["capacity_mw"] = pd.to_numeric(
        valid["capacity_mw"],
        errors="coerce"
    )

    valid[y] = pd.to_numeric(
        valid[y],
        errors="coerce"
    )

    # Remove missing values
    valid = valid.dropna(
        subset=["capacity_mw", y]
    )

    # Remove negative values
    valid = valid[
        (valid["capacity_mw"] >= 0) &
        (valid[y] >= 0)
    ]

    # Handle empty data
    if valid.empty:
        return go.Figure().update_layout(
            title="No valid generation data available"
        )

    # Create scatterplot
    fig = px.scatter(
        valid,
        x="capacity_mw",
        y=y,

        color=(
            "primary_fuel"
            if "primary_fuel" in valid.columns
            else None
        ),

        hover_name=(
            "name"
            if "name" in valid.columns
            else None
        ),

        hover_data={
            "capacity_mw": ":,.1f",
            y: ":,.1f"
        },

        labels={
            "capacity_mw": "Installed capacity (MW)",
            y: "Electricity generation (GWh)",
            "primary_fuel": "Fuel type"
        },

        opacity=0.65
    )

    # Improve marker appearance
    fig.update_traces(
        marker=dict(
            size=5
        )
    )

    # Improve layout
    fig.update_layout(
        autosize=True,

        # Remove duplicate title
        title=None,

        # Reduce margins
        margin=dict(
            l=65,
            r=15,
            t=20,
            b=55
        ),

        # Hide legend to maximize plot area
        showlegend=False,

        # Background
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="white",

        # Font
        font=dict(
            family="Arial",
            size=11,
            color="#334155"
        ),

        # Hover appearance
        hovermode="closest",

        # Keep interactions when updated
        uirevision="scatterplot"
    )

    # Configure X-axis
    fig.update_xaxes(
        title="Installed capacity (MW)",
        type="linear",
        showgrid=True,
        gridcolor="#e2e8f0",
        zeroline=False,
        tickformat="~s",
        nticks=6
    )

    # Configure Y-axis
    fig.update_yaxes(
        title="Electricity generation (GWh)",
        type="linear",
        showgrid=True,
        gridcolor="#e2e8f0",
        zeroline=False,
        tickformat="~s",
        nticks=6
    )

    return fig