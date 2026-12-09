# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo",
#     "matplotlib==3.10.9",
#     "numpy==2.4.4",
#     "ukceh-viresco @ git+https://github.com/NERC-CEH/viresco@v0.9.0",
#     "ukceh-catena",
#     "xarray==2026.4.0",
#     "xarray-annotated",
#     "xharvest[cosmos]",
# ]
#
# [tool.uv.sources]
# ukceh-catena = { git = "https://github.com/NERC-CEH/catena", rev = "v0.5.0" }
# xharvest = { git = "https://github.com/NERC-CEH/xharvest", branch = "main" }
#
# [tool.marimo-md-export]
# output = "docs/recipes/bucket.md"
# overflow = "scroll"
# ///
# ruff: noqa: B018, E501, F841, RUF001, RUF003, RUF100

import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium", app_title="The bucket at a COSMOS-UK site")


@app.cell
def _():
    from pathlib import Path

    import catena
    import marimo as mo
    import matplotlib.pyplot as plt
    import numpy as np

    recipe_dir = Path(__file__).parent
    config_path = recipe_dir / "config.toml"
    nodes_path = recipe_dir / "nodes.py"
    (recipe_dir / "results").mkdir(exist_ok=True)
    return catena, config_path, mo, nodes_path, np, plt, recipe_dir


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # The bucket at a COSMOS-UK site

    - Runs the [bucket](../models/bucket.md) at a [COSMOS-UK](https://cosmos.ceh.ac.uk) site, driven by the site's own rainfall and its Penman–Monteith potential evaporation, `pe`, as reference evapotranspiration.
    - Every assumption the bucket makes about the surface is a section of the config: [evapotranspiration](../models/evapotranspiration.md) takes the surface to be reference grass, and [interception](../models/interception.md) takes the canopy to intercept nothing.
    - Compares the bucket's water content with the site's neutron-sensor soil moisture.
    - The [soil moisture recipe](soil_moisture.md) does the same for SPLASH, and calibrates its capacity.

    | File | Contents |
    |---|---|
    | `config.toml` | The pipeline, from the COSMOS-UK file to the bucket's soil moisture |
    | `nodes.py` | Nodes turning COSMOS-UK's measurements into the bucket's forcing |
    | `data/cosmos.nc` | Two years of daily data at Chimney Meadows, Oxfordshire (lowland grassland), including the dry summer of 2022 |
    | `demo.py` | This notebook |

    The recipe is [`recipes/bucket`](https://github.com/NERC-CEH/viresco/tree/main/recipes/bucket). To run it:

    ```sh
    git clone https://github.com/NERC-CEH/viresco.git
    marimo edit --sandbox viresco/recipes/bucket/demo.py
    ```

    /// tip | From a terminal
    These made `data/cosmos.nc`; [My first pipeline](my_first_pipeline.md) says how to install xharvest.

    ```sh
    xharvest cosmos fetch CHIMN --start 2021-01-01 --end 2022-12-31 \
      --parameter cosmos_vwc --parameter precip --parameter snow \
      --parameter pe --out data/raw
    xharvest cosmos standardise data/raw/CHIMN_1D_20210101_20221231.json --out data/cosmos.nc
    ```
    ///

    COSMOS-UK data is under the [Open Government Licence](http://www.nationalarchives.gov.uk/doc/open-government-licence); [xharvest's docs](https://nerc-ceh.github.io/xharvest/providers/cosmos-uk/#citing-the-data) say how to cite it.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Is `pe` reference evapotranspiration?

    - COSMOS-UK computes `pe` with the FAO-56 Penman–Monteith equation, every half hour, from the site's measured net radiation, soil heat flux, air temperature, humidity, wind speed and pressure, and sums it to a daily total.
    - FAO-56's reference evapotranspiration is the same equation for a hypothetical surface of well-watered grass 0.12 m tall, with that surface's albedo.
    - The site's own net radiation makes `pe` a hybrid: close to the reference over grassland, as at Chimney Meadows, but higher over a darker surface such as a forest or heath.
    - So the recipe reads `pe` as reference evapotranspiration here, and would not at a forest site.
    """)


@app.cell(hide_code=True)
def _(config_path, mo):
    mo.md(f"""
    ## The pipeline

    - The file has `time` and `site` dimensions; the models take whatever dimensions the data has.
    - `[inputs.cosmos]`: the file's variable names, with `suffix = ""`.
    - `[bucket_nodes]`: imports `nodes.py`, and sets `max_soil_moisture`, the plant-available water at field capacity.
    - `[cosmos]`: no `_import_path`, since xharvest registers its nodes under that name. Its [`cosmos_vwc_snow_masked`](https://nerc-ceh.github.io/xharvest/providers/cosmos-uk/#xharvest.cosmos.nodes.cosmos_vwc_snow_masked) drops days when snow corrupts the COSMOS signal.
    - `[evapotranspiration]` and `[interception]`: each key is its default, written out because it is an assumption.
    - `[bucket]`: the store starts from a year's spin-up, so no initial state is needed.
    - `[couplings]`: `volumetric_water_content_from = "bucket"` turns the store into a water content, comparable with the probe's.

    ```toml
    {config_path.read_text()}
    ```
    """)


@app.cell(hide_code=True)
def _(mo, nodes_path):
    mo.md(rf"""
    ## The nodes

    ```python
    {nodes_path.read_text()}
    ```
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The DAG
    """)


@app.cell
def _(catena, config_path):
    catena.build_graph(config_path)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Validate, then run
    """)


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


@app.cell
def _(catena, config_path, mo, recipe_dir):
    run = catena.run(config_path)

    mo.md(
        f"Completed in {run.elapsed:.2f}s, writing "
        + ", ".join(f"`{out.path.relative_to(recipe_dir)}`" for out in run.written)
        + "."
    )
    return (run,)


@app.cell
def _(run):
    # @output: results
    results = run.outputs["bucket"].isel(site=0)
    dates = results.indexes["time"]
    results
    return dates, results


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Soil moisture

    - The bucket's volumetric water content, `bucket_porosity` times the store over the full store, against COSMOS-UK's, snow days masked.
    - The probe's water content never falls to zero, and the bucket's store is measured from the wilting point, so expect the shapes to agree better than the levels.
    """)


@app.cell
def _(dates, np, plt, results):
    # @output: fig-soil-moisture
    _observed = results["cosmos_vwc_snow_masked"].values / 100
    _modelled = results["volumetric_water_content"].values
    _mask = ~np.isnan(_observed)
    _r = np.corrcoef(_observed[_mask], _modelled[_mask])[0, 1]
    _fig, _ax = plt.subplots(figsize=(12, 4))
    _ax.plot(dates, _observed, color="k", lw=1, label="COSMOS-UK")
    _ax.plot(dates, _modelled, color="tab:blue", lw=1, label=f"Bucket (r = {_r:.2f})")
    _ax.set_ylabel("Volumetric water content (m³ m⁻³)")
    _ax.legend()
    _ax.grid(True)
    _fig.tight_layout()
    _fig


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Where the water goes

    - Totals over the two years: throughfall leaves as evapotranspiration, runoff and drainage, and the remainder is the change in store.
    - Actual evapotranspiration is well under the demand. The stress term, $(S/S_{full})^{1.4}$, rations evaporation as soon as the store falls below full, not only once it falls below field capacity; whether that or a stress referred to field capacity fits COSMOS-UK sites better is an open question.
    """)


@app.cell
def _(mo, results):
    _totals = {
        name: float(results[name].sum())
        for name in (
            "throughfall",
            "reference_evapotranspiration",
            "actual_evapotranspiration",
            "runoff",
            "drainage",
        )
    }
    mo.md(
        "| Term | Total (mm) |\n|---|---|\n"
        + "\n".join(f"| `{name}` | {total:.0f} |" for name, total in _totals.items())
    )


@app.cell
def _(dates, plt, results):
    # @output: fig-evapotranspiration
    _fig, _ax = plt.subplots(figsize=(12, 4))
    _ax.plot(
        dates,
        results["reference_evapotranspiration"],
        color="0.6",
        lw=1,
        label="Reference (COSMOS-UK pe)",
    )
    _ax.plot(
        dates,
        results["actual_evapotranspiration"],
        color="tab:green",
        lw=1,
        label="Actual (bucket)",
    )
    _ax.set_ylabel("Evapotranspiration (mm d⁻¹)")
    _ax.legend()
    _ax.grid(True)
    _fig.tight_layout()
    _fig


if __name__ == "__main__":
    app.run()
