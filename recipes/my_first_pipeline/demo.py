# /// script
# requires-python = ">=3.13"
# dependencies = [
#   "ukceh-viresco==0.8.0",
#   "ukceh-catena",
#   "marimo",
#   "matplotlib==3.10.9",
#   "xarray",
#   "xarray-annotated",
# ]
#
# [tool.uv.sources]
# ukceh-viresco = { path = "../.." }
# ukceh-catena = { git = "https://github.com/NERC-CEH/catena", tag = "v0.5.0rc1" }
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium", app_title="My first pipeline")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # My first pipeline

    <!-- stub: what this recipe shows, and who it is for. -->

    - SPLASH on two years of real weather from a [COSMOS-UK](https://cosmos.ceh.ac.uk/) site, compared with the soil moisture the site measured.
    - Shows how to prepare a dataset's variables for a model with nodes of your own.

    | File | Contents |
    |---|---|
    | `config.toml` | The pipeline |
    | `nodes.py` | Functions that prepare the COSMOS-UK data for SPLASH |
    | `data/cosmos.nc` | The COSMOS-UK data, downloaded with [xharvest](https://nerc-ceh.github.io/xharvest/) |
    | `demo.py` | This notebook |

    The recipe is [`recipes/my_first_pipeline`](https://github.com/SatTerC/viresco/tree/main/recipes/my_first_pipeline). To run it, with [uv](https://docs.astral.sh/uv/):

    ```sh
    git clone https://github.com/SatTerC/viresco.git
    marimo edit --sandbox viresco/recipes/my_first_pipeline/demo.py
    ```

    Each step is also one terminal command, run from the recipe directory; the boxes say which.
    """)
    return


@app.cell
def _():
    from pathlib import Path

    import catena
    import marimo as mo
    import matplotlib.pyplot as plt
    import xarray as xr

    recipe_dir = Path(__file__).parent
    config_path = recipe_dir / "config.toml"
    (recipe_dir / "results").mkdir(exist_ok=True)
    return catena, config_path, mo, plt, recipe_dir, xr


@app.cell(hide_code=True)
def _(config_path, mo):
    mo.md(rf"""
    ## Step 1: The configuration

    ```toml
    {config_path.read_text()}
    ```

    - `[inputs.cosmos]`, `[inputs.site]`: variables from the data file, each a node of the pipeline.
        - List form: the node is the variable's name plus a suffix; `suffix = ""` drops it, so `ta` is the node `ta`.
        - Mapping form: names the node, so the file's `lat` coordinate is the node `latitude`.
    - `[cosmos_nodes]`: the functions in `nodes.py`, and their `bucket_capacity` setting.
    - `[splash]`: the model. `sunshine_fraction_method = "shortwave"` derives sunshine fraction from measured radiation (Step 3).
    - `[outputs.daily]`: what to save. `suffix = ""` because daily nodes have [bare names](../models/index.md#naming).
    - Paths are relative to the config.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 2: The input data

    - [COSMOS-UK](https://cosmos.ceh.ac.uk/): UK soil moisture monitoring sites, each with a weather station.
    - `data/cosmos.nc`: two years of daily data from Chimney Meadows (`CHIMN`), Oxfordshire, committed with the recipe.
    - Fetched with [xharvest](https://nerc-ceh.github.io/xharvest/), which writes data catena reads as it is.

    /// tip | From a terminal
    Install xharvest's command-line tool once:

    ```sh
    uv tool install "xharvest[cosmos] @ git+https://github.com/NERC-CEH/xharvest"
    ```

    These made `data/cosmos.nc`: `fetch` downloads raw data into `data/raw/`, `standardise` combines it into one netCDF file.

    ```sh
    xharvest cosmos fetch CHIMN --start 2021-01-01 --end 2022-12-31 \
      --parameter precip --parameter swin --parameter ta --parameter cosmos_vwc \
      --out data/raw
    xharvest cosmos standardise data/raw/CHIMN_1D_20210101_20221231.json --out data/cosmos.nc
    ```

    - `fetch` names each file `<site>_1D_<start>_<end>.json`; for another site or period, change both commands.
    - `xharvest cosmos sites` lists every site and its period of record.
    ///
    """)
    return


@app.cell
def _(recipe_dir, xr):
    cosmos = xr.open_dataset(recipe_dir / "data" / "cosmos.nc")
    cosmos
    return (cosmos,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    - Every variable carries a `units` attribute, checked against what each model declares before anything runs.
    - A missing or different unit is an error, even one pint could convert: `swin` is in megajoules where SPLASH declares joules.
    """)
    return


@app.cell(hide_code=True)
def _(mo, recipe_dir):
    mo.md(rf"""
    ## Step 3: Preparing the data

    <!-- stub: COSMOS-UK has nearly what SPLASH needs, not quite in its form; nodes.py bridges the gap. -->

    ```python
    {(recipe_dir / "nodes.py").read_text()}
    ```

    - Each function is a node: its name is what it produces, its parameters what it reads. `temperature(ta)` makes SPLASH's `temperature` from the input `ta`.
    - `Unit` annotations are what catena checks: `shortwave_radiation` takes MJ m-2 d-1 and returns W m-2.
    - Gaps are filled because SPLASH refuses a missing day.
    - `bucket_capacity`, after the `*`, is a setting from `[cosmos_nodes]`, not a node. COSMOS-UK doesn't measure it, so it is a guess here; the [soil moisture recipe](soil_moisture.md) calibrates it.
    - Sunshine fraction has no function: COSMOS-UK doesn't measure it, and `sunshine_fraction_method = "shortwave"` recovers it from shortwave radiation ([SPLASH](../models/splash.md#sunshine-fraction-from-measured-radiation)).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 4: Build the pipeline

    - The pipeline is a graph: inputs, the functions in `nodes.py`, and SPLASH.
    - Each node shows its unit; the outputs the config asks for are highlighted.

    /// tip | From a terminal
    `catena graph --png config.toml` writes `pipeline.png` and `pipeline.dot`; it needs [Graphviz](https://graphviz.org/download/).
    ///
    """)
    return


@app.cell
def _(catena, config_path):
    catena.build_graph(config_path)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 5: Check the pipeline

    A dry run checks the config, inputs, wiring, units and outputs without running a model.

    /// tip | From a terminal
    `catena run --dry-run config.toml`
    ///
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
    ## Step 6: Run the pipeline

    - `catena.run` loads, builds, computes what `[outputs.daily]` names, and writes it.
    - It returns a `RunReport`: `report.outputs` holds one Dataset per output section; `report.written` says where each file went.

    /// tip | From a terminal
    `catena run config.toml` writes the same `results/daily.nc`.
    ///
    """)
    return


@app.cell
def _(catena, config_path):
    report = catena.run(config_path)

    report.outputs["daily"]
    return (report,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Step 7: Compare with the measurements

    - SPLASH's soil moisture is a bucket depth in mm; the COSMOS probe measures volumetric water content of the top few tens of cm, in %.
    - So compare shapes, on separate axes: when the soil wets up and dries out.
    - The [soil moisture recipe](soil_moisture.md) fits `bucket_capacity` so the shapes agree.
    """)
    return


@app.cell
def _(cosmos, plt, report):
    soil_moisture = report.outputs["daily"]["soil_moisture"].isel(site=0)
    measured = cosmos["cosmos_vwc"].isel(site=0)

    fig, ax = plt.subplots(figsize=(10, 3.5))
    ax.plot(soil_moisture["time"], soil_moisture, color="tab:blue", lw=1)
    ax.set_ylabel("SPLASH soil moisture (mm)", color="tab:blue")
    twin = ax.twinx()
    twin.plot(measured["time"], measured, color="k", lw=1)
    twin.set_ylabel("COSMOS-UK water content (%)")
    fig.tight_layout()
    fig
    return


if __name__ == "__main__":
    app.run()
