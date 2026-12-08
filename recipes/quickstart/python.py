# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "ukceh-viresco @ git+https://github.com/SatTerC/viresco@v0.9.0rc1",
#   "ukceh-catena",
#   "marimo",
#   "matplotlib==3.10.9",
#   "xarray",
# ]
#
# [tool.uv.sources]
# ukceh-catena = { git = "https://github.com/NERC-CEH/catena", rev = "v0.5.0rc1" }
#
# [tool.marimo-md-export]
# output = "docs/guides/quickstart-python.md"
# overflow = "scroll"
#
# [tool.marimo-md-export.frontmatter]
# icon = "lucide/code"
# ///
# ruff: noqa: B018, E501, F841, RUF001, RUF003, RUF100

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium", app_title="Quickstart: Python")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Quickstart: Python

    <!-- stub: when you would drive a pipeline from Python rather than the command line: notebooks, plots, sweeps and calibration. -->

    - The same pipeline as [Quickstart: command line](quickstart.md), run from Python, then run again with different settings without rebuilding it.
    - Starts from the files that guide leaves: `config.toml` and `inputs.nc`. Run this in the same directory.
    - This page is a [marimo](https://marimo.io) notebook, [`recipes/quickstart/python.py`](https://github.com/SatTerC/viresco/tree/main/recipes/quickstart/python.py), beside a copy of both files. To run it yourself, with [uv](https://docs.astral.sh/uv/):

    ```sh
    git clone https://github.com/SatTerC/viresco.git
    marimo edit --sandbox viresco/recipes/quickstart/python.py
    ```
    """)
    return


@app.cell
def _():
    from pathlib import Path

    import catena
    import marimo as mo
    import matplotlib.pyplot as plt
    import xarray as xr

    config_path = Path(__file__).parent / "config.toml"
    return catena, config_path, mo, plt, xr


@app.cell(hide_code=True)
def _(config_path, mo):
    mo.md(f"""
    ## The config

    The command-line guide's `config.toml`: SPLASH, reading `inputs.nc` and writing soil moisture.

    ```toml
    {config_path.read_text()}
    ```
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Check the pipeline

    - `catena.dry_run` makes the same checks as `catena run --dry-run`, without running the model.
    - It returns a report with one entry per stage, rather than printing.
    """)
    return


@app.cell
def _(catena, config_path, mo):
    dry = catena.dry_run(config_path)

    mo.md(
        "| Stage | Status | Detail |\n|---|---|---|\n"
        + "\n".join(
            f"| `{stage.name}` | {stage.status} | {stage.detail} |"
            for stage in dry.stages
        )
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Draw the pipeline

    `catena.build_graph` returns the drawing `catena graph` writes; a notebook displays it as it is.
    """)
    return


@app.cell
def _(catena, config_path):
    catena.build_graph(config_path)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Run the pipeline

    - `catena.run` writes `outputs/daily.nc`, as `catena run` does.
    - It also returns a `RunReport`: `report.outputs` holds one Dataset per output section, here `outputs`, so the results are already in memory.
    - `report.written` says where each file went.
    """)
    return


@app.cell
def _(catena, config_path):
    report = catena.run(config_path)
    report.outputs["outputs"]
    return (report,)


@app.cell
def _(plt, report):
    _fig, _ax = plt.subplots(figsize=(10, 3))
    report.outputs["outputs"]["soil_moisture"].squeeze().plot(ax=_ax, color="k", lw=1)
    _ax.set(title="", ylabel="Soil moisture (mm)")
    _fig.tight_layout()
    _fig
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Run it again with different values

    <!-- stub: why you'd want this: sweeps, sensitivity, calibration. -->

    - `catena.run` builds the pipeline every time. To run it many times, build its driver once and execute that.
    - `driver.execute` takes the inputs and the nodes to compute; `overrides` replaces any node's value for that call.
    - Here `max_soil_moisture`, SPLASH's bucket capacity, which is read from `inputs.nc`, takes a few other values.
    - An override must carry its units, as a loaded input does.
    - The [soil moisture recipe](../recipes/soil_moisture.md) calibrates `max_soil_moisture` this way.
    """)
    return


@app.cell
def _(catena, config_path, xr):
    config = catena.load_config(config_path)
    driver = catena.build_driver_from_config(config)
    inputs = catena.load_inputs(config.input_specs)

    sweep = {}
    for capacity in (50.0, 100.0, 200.0, 300.0):
        outputs = driver.execute(
            ["soil_moisture"],
            inputs=inputs,
            overrides={
                "max_soil_moisture": xr.DataArray(capacity, attrs={"units": "mm"})
            },
        )
        sweep[capacity] = outputs["soil_moisture"].squeeze()
    return (sweep,)


@app.cell
def _(plt, sweep):
    _fig, _ax = plt.subplots(figsize=(10, 3))
    for _capacity, _soil_moisture in sweep.items():
        _ax.plot(
            _soil_moisture["time"], _soil_moisture, lw=1, label=f"{_capacity:g} mm"
        )
    _ax.set_ylabel("Soil moisture (mm)")
    _ax.legend(title="max_soil_moisture")
    _fig.tight_layout()
    _fig
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Next steps

    - [Running on your own data](own-data.md): point the inputs at your files.
    - [My first pipeline](../recipes/my_first_pipeline.md): SPLASH on real data from a COSMOS-UK site, with nodes of your own.
    - catena: [driving a pipeline from Python](https://nerc-ceh.github.io/catena/guides/run/drive-from-python.html) and its [Python API](https://nerc-ceh.github.io/catena/reference/python-api.html).
    """)
    return


if __name__ == "__main__":
    app.run()
