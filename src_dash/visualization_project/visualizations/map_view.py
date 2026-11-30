import os
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import math

from src_dash.visualization_project.visualizations.fuel_colors import (FUEL_COLORS)

CARTO_API_KEY = "cb1_5ij1_1_775772f35d176c15c0b32c70"


def create_map(data, zoom=1):

    # Handle missing data
    if data is None or data.empty:
        return go.Figure().update_layout(
            title="Power plant locations (dataset not loaded)"
        )

    # Prepare data
    valid = data.dropna(
        subset=["latitude", "longitude"]
    ).copy()

    # Convert numerical columns
    for column in ["latitude", "longitude", "capacity_mw"]:
        if column in valid.columns:
            valid[column] = pd.to_numeric(
                valid[column],
                errors="coerce"
            )

    valid = valid.dropna(
        subset=["latitude", "longitude"]
    )

    # Ensure capacity is valid for marker sizing
    valid["capacity_mw"] = valid["capacity_mw"].clip(lower=0)

    # Shorten long power plant names
    valid["display_name"] = (
        valid["name"]
        .fillna("Unknown plant")
        .astype(str)
        .apply(
            lambda name: name[:27] + "..."
            if len(name) > 30
            else name
        )
    )

    # Create map
    fig = px.scatter_mapbox(
        valid,

        lat="latitude",
        lon="longitude",

        color="primary_fuel",
        color_discrete_map=FUEL_COLORS,
        size="capacity_mw",

        hover_name="display_name",

        custom_data=[
            "primary_fuel",
            "capacity_mw",
            "country"
        ],

        zoom=zoom,

        size_max=14
    )

    # Compact hover tooltip
    fig.update_traces(
        hovertemplate=(
            "<b>%{hovertext}</b><br>"
            "Fuel: %{customdata[0]}<br>"
            "Capacity: %{customdata[1]:,.0f} MW<br>"
            "Country: %{customdata[2]}"
            "<extra></extra>"
        )
        
    )

    # CARTO Voyager vector style
    if CARTO_API_KEY:
        map_style = (
            "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/"
            f"style.json?key={CARTO_API_KEY}"
        )
    else:
        # Fallback if no API key is configured
        map_style = "open-street-map"

    # Configure map appearance
    fig.update_layout(
        mapbox_style=map_style,
        
        mapbox=dict(
            center=dict(
                lat=15,
                lon=0
            ),
            zoom=zoom
        ),

        margin=dict(
            l=0,
            r=0,
            t=0,
            b=0
        ),

        showlegend=False,
        autosize=True,

        paper_bgcolor="white",

        hoverlabel=dict(
            font=dict(
                family="Arial",
                size=11,
                color="white"
            ),
            align="left"
        )
    )

    return fig

def calculate_marker_sizes(capacities, visible_mask):

    capacities = np.asarray(capacities, dtype=float)
    visible_mask = np.asarray(visible_mask, dtype=bool)

    visible_capacities = capacities[
        visible_mask & np.isfinite(capacities)
    ]

    if len(visible_capacities) == 0:
        return np.full(len(capacities), 4.0)

    reference_capacity = max(
        np.percentile(visible_capacities, 95),
        1
    )

    sizes = 24 * np.sqrt(
        np.clip(capacities, 0, None) / reference_capacity
    )

    return np.clip(sizes, 2, 32)

def get_visible_plants(data, bounds):

    if bounds is None:
        return np.ones(len(data), dtype=bool)

    west = bounds["_sw"]["lng"]
    east = bounds["_ne"]["lng"]

    south = bounds["_sw"]["lat"]
    north = bounds["_ne"]["lat"]

    latitude_mask = (
        (data["latitude"] >= south) &
        (data["latitude"] <= north)
    )

    if west <= east:
        longitude_mask = (
            (data["longitude"] >= west) &
            (data["longitude"] <= east)
        )
    else:
        longitude_mask = (
            (data["longitude"] >= west) |
            (data["longitude"] <= east)
        )

    return (
        latitude_mask & longitude_mask
    ).to_numpy()

def longitude_to_x(lon):
    return (lon + 180) / 360


def latitude_to_y(lat):
    lat = np.clip(lat, -85.0511, 85.0511)
    lat_rad = np.radians(lat)

    return (
        1 - np.arcsinh(np.tan(lat_rad)) / np.pi
    ) / 2


def get_viewport_bounds(center, zoom, width, height):

    tile_size = 512
    world_size = tile_size * (2 ** zoom)

    center_x = longitude_to_x(center["lon"])
    center_y = latitude_to_y(center["lat"])

    half_width = width / (2 * world_size)
    half_height = height / (2 * world_size)

    west_x = center_x - half_width
    east_x = center_x + half_width

    north_y = center_y - half_height
    south_y = center_y + half_height

    west = west_x * 360 - 180
    east = east_x * 360 - 180

    def y_to_lat(y):
        return np.degrees(
            np.arctan(
                np.sinh(np.pi * (1 - 2 * y))
            )
        )

    north = y_to_lat(north_y)
    south = y_to_lat(south_y)

    return {
        "_sw": {"lat": south, "lng": west},
        "_ne": {"lat": north, "lng": east}
    }