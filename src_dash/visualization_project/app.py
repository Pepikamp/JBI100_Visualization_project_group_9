import numpy as np
import pandas as pd

from pathlib import Path

from dash import Dash, dcc, html, Input, Output, State, ctx, Patch
from dash.exceptions import PreventUpdate

from src_dash.visualization_project.data.load_data import (load_power_plants)
from src_dash.visualization_project.visualizations.map_view import (create_map, get_visible_plants, get_viewport_bounds)
from src_dash.visualization_project.visualizations.scatterplot import (create_scatterplot)
from src_dash.visualization_project.visualizations.fuel_pie import (create_fuel_pie)
from src_dash.visualization_project.visualizations.fuel_bar import (create_fuel_bar)
from src_dash.visualization_project.visualizations.capacity_boxplot import (create_capacity_boxplot)


def create_app():

    # --------------------------------------------------
    # INITIALIZE APPLICATION
    # --------------------------------------------------

    assets_dir = Path(__file__).resolve().parent / "assets"

    app = Dash(
        __name__,
        title="Power Plant Explorer",
        assets_folder=str(assets_dir),
        suppress_callback_exceptions=True,
    )

    # --------------------------------------------------
    # LOAD AND PREPARE DATA
    # --------------------------------------------------

    data = load_power_plants().copy()

    data["primary_fuel"] = (
        data["primary_fuel"]
        .astype("string")
        .str.strip()
        .fillna("Unknown")
    )

    for column in ["latitude", "longitude", "capacity_mw"]:
        data[column] = pd.to_numeric(data[column], errors="coerce")

    valid_data = data.dropna(
        subset=["latitude", "longitude"]
    ).copy()

    # --------------------------------------------------
    # CREATE INITIAL FIGURES
    # --------------------------------------------------

    fullscreen_figure = create_map(data, zoom=1.5)
    dashboard_figure = create_map(data, zoom=0.4)

    scatter_figure = create_scatterplot(data)
    #fuel_pie_figure = create_fuel_pie(data)
    fuel_bar_figure = create_fuel_bar(data)

    capacity_boxplot_figure = create_capacity_boxplot(data)

    fullscreen_figure.update_layout(uirevision="fullscreen-map")
    dashboard_figure.update_layout(uirevision="dashboard-map")

    # --------------------------------------------------
    # GRAPH CONFIGURATION
    # --------------------------------------------------

    graph_config = {
        "displayModeBar": True,
        "displaylogo": False,
        "responsive": True,
        "scrollZoom": True,
    }

    fuel_chart_config = {
        "displayModeBar": False,
        "displaylogo": False,
        "responsive": True,
        "scrollZoom": False,
    }

    # --------------------------------------------------
    # HELPER: FILTER MAP
    # --------------------------------------------------

    def filter_map_figure(figure, selected_fuel, selected_countries):

        if not figure:
            raise PreventUpdate

        filtered_data = data

        if selected_countries:
            filtered_data = filtered_data[
                filtered_data["country"].isin(selected_countries)
            ]

        if selected_fuel is not None:
            filtered_data = filtered_data[
                filtered_data["primary_fuel"] == selected_fuel
            ]

        map_layout = figure.get("layout", {}).get("mapbox", {})

        zoom = map_layout.get("zoom", 1.5)
        center = map_layout.get(
            "center",
            {"lat": 15, "lon": 0}
        )

        new_figure = create_map(filtered_data, zoom=zoom)

        new_figure.update_layout(
            mapbox=dict(
                center=center,
                zoom=zoom
            )
        )

        return new_figure

    # --------------------------------------------------
    # HELPER: DYNAMIC MARKER SCALING
    # --------------------------------------------------

    def resize_markers(relayout_data, figure, width, height):

        if not relayout_data or not figure:
            raise PreventUpdate

        if not any(
            key.startswith("mapbox.")
            for key in relayout_data
        ):
            raise PreventUpdate

        map_layout = figure["layout"].get("mapbox", {})

        center = map_layout.get(
            "center",
            {"lat": 15, "lon": 0},
        )

        zoom = map_layout.get("zoom", 1.5)

        if "mapbox.center" in relayout_data:
            center = relayout_data["mapbox.center"]

        if "mapbox.zoom" in relayout_data:
            zoom = relayout_data["mapbox.zoom"]

        bounds = get_viewport_bounds(
            center,
            zoom,
            width,
            height,
        )

        visible_mask = get_visible_plants(
            valid_data,
            bounds,
        )

        capacities = valid_data["capacity_mw"].to_numpy()

        visible_capacities = capacities[
            visible_mask & np.isfinite(capacities)
        ]

        if len(visible_capacities) == 0:
            raise PreventUpdate

        reference_capacity = max(
            np.percentile(visible_capacities, 95),
            1,
        )

        zoom_factor = np.clip(
            0.35 + 0.12 * zoom,
            0.4,
            1.0,
        )

        patch = Patch()

        for i, trace in enumerate(figure["data"]):

            if trace.get("type") != "scattermapbox":
                continue

            customdata = np.asarray(
                trace.get("customdata", []),
                dtype=object,
            )

            if customdata.ndim != 2 or customdata.shape[1] < 2:
                continue

            trace_capacities = pd.to_numeric(
                customdata[:, 1],
                errors="coerce",
            )

            trace_capacities = np.nan_to_num(
                trace_capacities,
                nan=0.0,
            )

            marker_sizes = (
                14
                * zoom_factor
                * np.sqrt(
                    np.clip(trace_capacities, 0, None)
                    / reference_capacity
                )
            )

            marker_sizes = np.clip(
                marker_sizes,
                1.5,
                18,
            )

            patch["data"][i]["marker"]["size"] = (
                marker_sizes.tolist()
            )

            patch["data"][i]["marker"]["sizemode"] = "diameter"
            patch["data"][i]["marker"]["sizeref"] = 1

        return patch

    # --------------------------------------------------
    # APPLICATION LAYOUT
    # --------------------------------------------------

    app.layout = html.Div([

        # ==============================================
        # FLOATING HEADER
        # ==============================================

        html.Header([

            html.Div([

                html.H2("POWER PLANT EXPLORER"),

                html.Span("Global energy infrastructure"),

            ],
                id="header-title",
                className="header-title",
            ),

            html.Div([

                html.Button(
                    "Clear Selection",
                    id="clear-selection",
                    n_clicks=0,
                    className="clear-selection-button",
                    style={"display": "none"},
                ),

                html.Button(
                    "Details",
                    id="details-button",
                    n_clicks=0,
                    className="details-button",
                ),

                html.Button(
                    "ⓘ",
                    id="info-button",
                    n_clicks=0,
                    className="info-button",
                    title="How to use the visualization",
                ),

            ], className="header-actions"),

        ],
            id="app-header",
            className="app-header",
        ),

        # ==============================================
        # VISUALIZATION CONTAINER
        # ==============================================

        html.Div([

            # ------------------------------------------
            # FULLSCREEN MAP
            # ------------------------------------------

            html.Div(

                dcc.Graph(
                    id="fullscreen-map-graph",
                    figure=fullscreen_figure,
                    className="fullscreen-graph",
                    responsive=True,
                    config=graph_config,
                ),

                id="fullscreen-view",
                className="fullscreen-map",
                style={"display": "block"},
            ),

            # ------------------------------------------
            # DASHBOARD
            # ------------------------------------------

            html.Div([

                # TOP LEFT: WORLD MAP
                html.Div([

                    html.H3(
                        "Global Power Plants",
                        className="map-panel-title",
                    ),

                    dcc.Graph(
                        id="dashboard-map-graph",
                        figure=dashboard_figure,
                        className="dashboard-graph",
                        responsive=True,
                        config=graph_config,
                    ),

                ], className="dashboard-panel map-panel"),

                # TOP RIGHT: SCATTERPLOT
                html.Div([

                    html.H3("Capacity vs Mean Annual Generation"),

                    dcc.Graph(
                        id="scatterplot",
                        figure=scatter_figure,
                        className="dashboard-graph",
                        responsive=True,
                        config=graph_config,
                    ),

                ], className="dashboard-panel"),

                # BOTTOM LEFT: CAPACITY BOXPLOTS

                html.Div([

                    html.H3("Installed Capacity by Fuel Type"),

                    dcc.Graph(
                        id="capacity-boxplot",
                        figure=capacity_boxplot_figure,
                        className="dashboard-graph",
                        responsive=True,
                        config=fuel_chart_config,
                    ),

                ], className="dashboard-panel"),

                # BOTTOM RIGHT: FUEL DISTRIBUTION
                html.Div([

                    html.H3("Fuel Type Distribution"),

                    dcc.Graph(
                        id="fuel-bar",
                        figure=fuel_bar_figure,
                        className="dashboard-graph",
                        responsive=True,
                        config=fuel_chart_config,
                    ),

                ], className="dashboard-panel"),

            ],
                id="dashboard-view",
                className="dashboard-grid",
                style={"display": "none"},
            ),

        ],
            id="visualization-container",
            className="visualization-container",
        ),

        # ==============================================
        # SHARED SELECTION STATE
        # ==============================================

        dcc.Store(
            id="selected-fuel",
            data=None,
        ),

        dcc.Store(
            id="selected-countries",
            data=[],
        ),

        # ==============================================
        # INFORMATION OVERLAY
        # ==============================================

        html.Div(

            html.Div([

                html.Div([

                    html.H2("How to use the explorer"),

                    html.Button(
                        "×",
                        id="close-info",
                        n_clicks=0,
                        className="close-info",
                    ),

                ], className="info-header"),

                html.P(
                    "Explore power plants around the world and discover "
                    "how electricity generation differs across locations "
                    "and fuel types.",
                    className="info-intro",
                ),

                html.H3("World map"),

                html.P(
                    "Each colored circle represents a power plant. "
                    "Colors indicate the primary fuel type, while "
                    "circle sizes represent installed capacity.",
                ),

                html.Ul([
                    html.Li(
                        "Hover over a circle to view information about "
                        "a power plant."
                    ),
                    html.Li("Scroll to zoom in or out."),
                    html.Li("Click and drag to move around the map."),
                    html.Li(
                        "Use box or lasso selection to select countries."
                    ),
                    html.Li(
                        "Click Clear Selection to reset the filters."
                    ),
                ]),

                html.H3("Detailed dashboard"),

                html.P(
                    "Click Details to open the dashboard containing "
                    "four visualization panels."
                ),

                html.Ul([
                    html.Li(
                        "Top left: Geographic distribution of power plants."
                    ),
                    html.Li(
                        "Top right: Installed capacity versus generation."
                    ),
                    html.Li(
                        "Bottom right: Interactive fuel type distribution."
                    ),
                    html.Li(
                        "Click a fuel bar to filter the world map. "
                        "Click it again to remove the fuel filter."
                    ),
                    html.Li(
                        "Bottom left: Installed capacity distributions "
                        "for different fuel types."
                    ),

                    html.Li(
                        "Select a fuel bar or boxplot to filter the "
                        "world map and highlight the selected fuel."
                    ),
                ]),

            ], className="info-panel"),

            id="info-overlay",
            className="info-overlay",
            style={"display": "none"},

        ),

    ], className="app-container")

    # --------------------------------------------------
    # CALLBACK: SWITCH VIEWS
    # --------------------------------------------------

    @app.callback(
        Output("fullscreen-view", "style"),
        Output("dashboard-view", "style"),
        Output("details-button", "children"),
        Output("header-title", "style"),
        Output("app-header", "className"),
        Input("details-button", "n_clicks"),
    )
    def switch_view(n_clicks):

        if not n_clicks or n_clicks % 2 == 0:

            return (
                {"display": "block"},
                {"display": "none"},
                "Details",
                {"display": "block"},
                "app-header",
            )

        return (
            {"display": "none"},
            {"display": "grid"},
            "Back to Map",
            {"display": "none"},
            "app-header dashboard-header",
        )

    # --------------------------------------------------
    # CALLBACK: INFORMATION OVERLAY
    # --------------------------------------------------

    @app.callback(
        Output("info-overlay", "style"),
        Input("info-button", "n_clicks"),
        Input("close-info", "n_clicks"),
        prevent_initial_call=True,
    )
    def toggle_info(open_clicks, close_clicks):

        if ctx.triggered_id == "info-button":
            return {"display": "flex"}

        if ctx.triggered_id == "close-info":
            return {"display": "none"}

        raise PreventUpdate

    # --------------------------------------------------
    # CALLBACK: SELECT FUEL FROM DASHBOARD
    # --------------------------------------------------

    @app.callback(
        Output("selected-fuel", "data"),
        Input("fuel-bar", "clickData"),
        Input("capacity-boxplot", "clickData"),
        Input("scatterplot", "clickData"),
        Input("clear-selection", "n_clicks"),
        State("selected-fuel", "data"),
        prevent_initial_call=True,
    )
    def select_fuel(
        bar_click,
        boxplot_click,
        scatter_click,
        clear_clicks,
        current_fuel,
    ):

        triggered = ctx.triggered_id

        # --------------------------------------------------
        # CLEAR SELECTION
        # --------------------------------------------------

        if triggered == "clear-selection":
            return None

        # --------------------------------------------------
        # BAR CHART SELECTION
        # --------------------------------------------------

        if triggered == "fuel-bar":

            if not bar_click:
                raise PreventUpdate

            points = bar_click.get("points", [])

            if not points:
                raise PreventUpdate

            clicked_fuel = points[0].get("y")

        # --------------------------------------------------
        # BOXPLOT SELECTION
        # --------------------------------------------------

        elif triggered == "capacity-boxplot":

            if not boxplot_click:
                raise PreventUpdate

            points = boxplot_click.get("points", [])

            if not points:
                raise PreventUpdate

            clicked_fuel = points[0].get("y")

        # --------------------------------------------------
        # SCATTERPLOT SELECTION
        # --------------------------------------------------

        elif triggered == "scatterplot":

            if not scatter_click:
                raise PreventUpdate

            points = scatter_click.get("points", [])

            if not points:
                raise PreventUpdate

            customdata = points[0].get("customdata")

            # Ignore capacity factor reference lines

            if not customdata or len(customdata) < 3:
                raise PreventUpdate

            clicked_fuel = customdata[2]

        else:

            raise PreventUpdate

        # --------------------------------------------------
        # VALIDATE SELECTION
        # --------------------------------------------------

        if not clicked_fuel:
            raise PreventUpdate

        # Clicking the same fuel again removes the filter

        if clicked_fuel == current_fuel:
            return None

        return clicked_fuel

    # --------------------------------------------------
    # CALLBACK: SELECT COUNTRIES FROM EITHER MAP
    # --------------------------------------------------

    @app.callback(
        Output("selected-countries", "data"),
        Input("fullscreen-map-graph", "selectedData"),
        Input("dashboard-map-graph", "selectedData"),
        Input("clear-selection", "n_clicks"),
        prevent_initial_call=True,
    )
    def select_countries(
        fullscreen_selection,
        dashboard_selection,
        clear_clicks,
    ):

        triggered = ctx.triggered_id

        if triggered == "clear-selection":
            return []

        if triggered == "fullscreen-map-graph":
            selection = fullscreen_selection

        elif triggered == "dashboard-map-graph":
            selection = dashboard_selection

        else:
            raise PreventUpdate

        if not selection:
            raise PreventUpdate

        points = selection.get("points", [])

        if not points:
            raise PreventUpdate

        countries = set()

        for point in points:

            customdata = point.get("customdata")

            if customdata and len(customdata) > 2:

                country = customdata[2]

                if country and not pd.isna(country):
                    countries.add(str(country))

        if not countries:
            raise PreventUpdate

        return sorted(countries)

    # --------------------------------------------------
    # CALLBACK: SHOW CLEAR SELECTION BUTTON
    # --------------------------------------------------

    @app.callback(
        Output("clear-selection", "style"),
        Input("selected-countries", "data"),
        Input("selected-fuel", "data"),
    )
    def toggle_clear_button(countries, fuel):

        if countries or fuel:
            return {"display": "inline-flex"}

        return {"display": "none"}

    # --------------------------------------------------
    # CALLBACK: UPDATE FUEL BAR CHART
    # --------------------------------------------------

    @app.callback(
        Output("fuel-bar", "figure"),
        Input("selected-countries", "data"),
        Input("selected-fuel", "data"),
    )
    def update_fuel_bar(
        selected_countries,
        selected_fuel,
    ):

        filtered_data = data

        # Filter by countries selected on either map
        if selected_countries:

            filtered_data = data[
                data["country"].isin(selected_countries)
            ]

        return create_fuel_bar(
            filtered_data,
            selected_fuel=selected_fuel,
        )

    # --------------------------------------------------
    # CALLBACK: UPDATE CAPACITY BOXPLOT
    # --------------------------------------------------

    @app.callback(
        Output("capacity-boxplot", "figure"),
        Input("selected-countries", "data"),
        Input("selected-fuel", "data"),
    )
    def update_capacity_boxplot(
        selected_countries,
        selected_fuel,
    ):

        filtered_data = data

        # Filter by selected countries
        if selected_countries:

            filtered_data = data[
                data["country"].isin(selected_countries)
            ]

        return create_capacity_boxplot(
            filtered_data,
            selected_fuel=selected_fuel,
        )

    # --------------------------------------------------
    # CALLBACK: UPDATE SCATTERPLOT
    # --------------------------------------------------

    @app.callback(
        Output("scatterplot", "figure"),
        Input("selected-countries", "data"),
        Input("selected-fuel", "data"),
    )
    def update_scatterplot(
        selected_countries,
        selected_fuel,
    ):

        filtered_data = data

        # Filter by selected countries

        if selected_countries:

            filtered_data = data[
                data["country"].isin(selected_countries)
            ]

        return create_scatterplot(
            filtered_data,
            selected_fuel=selected_fuel,
        )

    # --------------------------------------------------
    # CALLBACK: FILTER FULLSCREEN MAP
    # --------------------------------------------------

    @app.callback(
        Output(
            "fullscreen-map-graph",
            "figure",
            allow_duplicate=True,
        ),
        Input("selected-fuel", "data"),
        Input("selected-countries", "data"),
        State("fullscreen-map-graph", "figure"),
        prevent_initial_call=True,
    )
    def update_fullscreen_map(
        selected_fuel,
        selected_countries,
        figure,
    ):

        return filter_map_figure(
            figure,
            selected_fuel,
            selected_countries,
        )

    # --------------------------------------------------
    # CALLBACK: FILTER DASHBOARD MAP
    # --------------------------------------------------

    @app.callback(
        Output(
            "dashboard-map-graph",
            "figure",
            allow_duplicate=True,
        ),
        Input("selected-fuel", "data"),
        Input("selected-countries", "data"),
        State("dashboard-map-graph", "figure"),
        prevent_initial_call=True,
    )
    def update_dashboard_map(
        selected_fuel,
        selected_countries,
        figure,
    ):

        return filter_map_figure(
            figure,
            selected_fuel,
            selected_countries,
        )

    # --------------------------------------------------
    # CALLBACK: RESIZE FULLSCREEN MARKERS
    # --------------------------------------------------

    @app.callback(
        Output(
            "fullscreen-map-graph",
            "figure",
            allow_duplicate=True,
        ),
        Input("fullscreen-map-graph", "relayoutData"),
        State("fullscreen-map-graph", "figure"),
        prevent_initial_call=True,
    )
    def resize_fullscreen_markers(relayout_data, figure):

        return resize_markers(
            relayout_data,
            figure,
            width=1200,
            height=700,
        )

    # --------------------------------------------------
    # CALLBACK: RESIZE DASHBOARD MARKERS
    # --------------------------------------------------

    @app.callback(
        Output(
            "dashboard-map-graph",
            "figure",
            allow_duplicate=True,
        ),
        Input("dashboard-map-graph", "relayoutData"),
        State("dashboard-map-graph", "figure"),
        prevent_initial_call=True,
    )
    def resize_dashboard_markers(relayout_data, figure):

        return resize_markers(
            relayout_data,
            figure,
            width=600,
            height=350,
        )

    return app


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)