from dash import Dash, dcc, html

from src_dash.visualization_project.data.load_data import load_power_plants
from src_dash.visualization_project.visualizations.map_view import create_map
from src_dash.visualization_project.visualizations.scatterplot import create_scatterplot


def create_app():
    app = Dash(__name__, title="Group 14 – Power Plant Explorer")

    print("Step 1: Loading data...")
    data = load_power_plants()
    print(f"Step 1 completed: {len(data)} records loaded.")

    print("Step 2: Creating map...")
    map_figure = create_map(data)
    print("Step 2 completed.")

    print("Step 3: Creating scatterplot...")
    scatter_figure = create_scatterplot(data)
    print("Step 3 completed.")

    app.layout = html.Main([
        html.H1("Global Power Plant Explorer"),
        html.P(f"Loaded {len(data):,} power plant records."),
        dcc.Graph(id="power-plant-map", figure=map_figure),
        dcc.Graph(id="capacity-generation-scatter", figure=scatter_figure),
    ])

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
