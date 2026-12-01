"""
Generate figures for the JBI100 interim report from the processed WRI
Global Power Plant Database.

Expected repository structure:
    data/processed/global_power_plant_database.csv
    scripts/generate_report_figures.py

Run from the repository root:
    python scripts/generate_report_figures.py

Figures are written to:
    figures/
"""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# Resolve paths relative to this script so the script can be run from any
# working directory.
REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = REPO_ROOT / "data" / "processed" / "global_power_plant_database.csv"
FIGURES_DIR = REPO_ROOT / "figures"


def load_data() -> pd.DataFrame:
    """Load the processed power plant dataset."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_PATH}\n"
            "Check that the processed CSV is present in data/processed/."
        )

    data = pd.read_csv(DATA_PATH)

    # Clean column labels and key categorical fields.
    data.columns = data.columns.str.strip()
    for column in ["primary_fuel", "country"]:
        if column in data.columns:
            data[column] = data[column].astype("string").str.strip()

    return data


def save_capacity_distribution(data: pd.DataFrame) -> None:
    """Plot installed capacity distribution using logarithmic x bins/scale."""
    capacity = pd.to_numeric(data["capacity_mw"], errors="coerce")
    capacity = capacity[capacity > 0].dropna()

    fig, ax = plt.subplots(figsize=(7.2, 4.5))

    bins = np.logspace(
        np.log10(capacity.min()),
        np.log10(capacity.max()),
        45,
    )
    ax.hist(capacity, bins=bins)
    ax.set_xscale("log")

    ax.set_xlabel("Installed capacity (MW, logarithmic scale)")
    ax.set_ylabel("Number of power plants")
    ax.set_title("Distribution of Installed Capacity")
    ax.grid(axis="y", alpha=0.25)

    fig.tight_layout()
    fig.savefig(
        FIGURES_DIR / "capacity_distribution.png",
        dpi=220,
        bbox_inches="tight",
    )
    plt.close(fig)


def save_fuel_distribution(data: pd.DataFrame) -> None:
    """Plot the number of power plants per primary fuel type."""
    fuel_counts = (
        data["primary_fuel"]
        .dropna()
        .value_counts()
        .sort_values()
    )

    fig, ax = plt.subplots(figsize=(7.2, 5.2))
    ax.barh(fuel_counts.index.astype(str), fuel_counts.values)

    ax.set_xlabel("Number of power plants")
    ax.set_ylabel("Primary fuel type")
    ax.set_title("Power Plants by Primary Fuel Type")
    ax.grid(axis="x", alpha=0.25)

    fig.tight_layout()
    fig.savefig(
        FIGURES_DIR / "fuel_distribution.png",
        dpi=220,
        bbox_inches="tight",
    )
    plt.close(fig)


def numeric_data_coverage(data: pd.DataFrame, column: str) -> float:
    """
    Return percentage of records with valid numeric data.

    This treats empty strings and non-numeric values as missing, rather than
    relying only on pandas' initial NA parsing.
    """
    values = pd.to_numeric(
        data[column].astype("string").str.strip().replace("", pd.NA),
        errors="coerce",
    )
    return values.notna().mean() * 100


def save_generation_coverage(data: pd.DataFrame) -> None:
    """Compare reported and estimated generation coverage by year."""
    years = list(range(2013, 2020))

    reported_coverage = []
    estimated_coverage = []

    for year in years:
        reported_column = f"generation_gwh_{year}"
        estimated_column = f"estimated_generation_gwh_{year}"

        reported_coverage.append(
            numeric_data_coverage(data, reported_column)
            if reported_column in data.columns
            else np.nan
        )

        estimated_coverage.append(
            numeric_data_coverage(data, estimated_column)
            if estimated_column in data.columns
            else np.nan
        )

    x = np.arange(len(years))
    width = 0.36

    fig, ax = plt.subplots(figsize=(7.2, 4.5))
    ax.bar(
        x - width / 2,
        reported_coverage,
        width,
        label="Reported",
    )
    ax.bar(
        x + width / 2,
        estimated_coverage,
        width,
        label="Estimated",
    )

    ax.set_xticks(x, years)
    ax.set_xlabel("Year")
    ax.set_ylabel("Records with data (%)")
    ax.set_ylim(0, 100)
    ax.set_title("Electricity Generation Data Coverage")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)

    fig.tight_layout()
    fig.savefig(
        FIGURES_DIR / "generation_coverage.png",
        dpi=220,
        bbox_inches="tight",
    )
    plt.close(fig)


def main() -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    data = load_data()

    save_capacity_distribution(data)
    save_fuel_distribution(data)
    save_generation_coverage(data)

    print("Report figures generated in:", FIGURES_DIR)
    print("- capacity_distribution.png")
    print("- fuel_distribution.png")
    print("- generation_coverage.png")


if __name__ == "__main__":
    main()
