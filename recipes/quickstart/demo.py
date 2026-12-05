# /// script
# requires-python = ">=3.13"
# dependencies = [
#   "ukceh-viresco==0.8.0",
#   "ukceh-catena",
#   "marimo",
#   "matplotlib==3.10.9",
#   "xarray",
# ]
#
# [tool.uv.sources]
# ukceh-viresco = { path = "../.." }
# ukceh-catena = { git = "https://github.com/NERC-CEH/catena", tag = "v0.5.0rc1" }
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium", app_title="Quickstart")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Quickstart

    <!-- stub: what this guide gets you, in a sentence: from an empty directory to SPLASH results, on synthetic data. -->

    - Builds and runs a one-model pipeline (SPLASH: soil moisture, evapotranspiration, runoff) on synthetic data; no data of your own needed.
    - Part 1 is the command line, plus one Python step to make the data; Part 2 opens the results in Python.
    - This page is a [marimo](https://marimo.io) notebook, [`recipes/quickstart/demo.py`](https://github.com/SatTerC/viresco/tree/main/recipes/quickstart/demo.py). To run it yourself, with [uv](https://docs.astral.sh/uv/):

    ```sh
    git clone https://github.com/SatTerC/viresco.git
    marimo edit --sandbox viresco/recipes/quickstart/demo.py
    ```

    - `--sandbox` installs everything it needs, viresco included; otherwise [install viresco](../index.md#installation) first.
    """)
    return


@app.cell
def _():
    import os
    import shlex
    import shutil
    import subprocess
    import sys
    import tomllib
    from pathlib import Path

    import catena
    import marimo as mo
    import matplotlib.pyplot as plt
    import xarray as xr

    return (
        Path,
        catena,
        mo,
        os,
        plt,
        shlex,
        shutil,
        subprocess,
        sys,
        tomllib,
        xr,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Part 1: In a terminal

    - Run each command from the pipeline's directory; type the line after the `$`.
    - The notebook runs them in `my_pipeline/` beside it, emptied first, since `catena init` will not overwrite a config.
    """)
    return


@app.cell(hide_code=True)
def _(Path, mo, os, shlex, shutil, subprocess, sys):
    workdir = Path(__file__).parent / "my_pipeline"
    shutil.rmtree(workdir, ignore_errors=True)
    workdir.mkdir()

    def sh(command: str) -> mo.Html:
        """Run ``command`` in ``workdir`` and show it with its output, as a terminal would.

        Executables are looked up beside this Python first, so that ``catena``
        resolves in a ``--sandbox`` environment.
        """
        args = shlex.split(command)
        local = Path(sys.executable).parent / args[0]
        if local.exists():
            args[0] = str(local)
        result = subprocess.run(
            args,
            cwd=workdir,
            capture_output=True,
            text=True,
            env=os.environ | {"NO_COLOR": "1", "TERM": "dumb", "COLUMNS": "88"},
        )
        output = (result.stdout + result.stderr).strip().replace(f"{workdir}/", "")
        if result.returncode:
            raise RuntimeError(f"`{command}` failed:\n{output}")
        return mo.md(f"```console\n$ {command}\n{output}\n```")

    def show_toml(path: Path, lead: str = "") -> mo.Html:
        """Show a TOML file as a highlighted block, after an optional sentence.

        One `mo.md` rather than a stack, so the docs export keeps it as markdown.
        """
        return mo.md(f"{lead}\n\n```toml\n{path.read_text()}\n```")

    return sh, show_toml, workdir


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Step 1: Generate a config

    `catena init` writes a config for the models you choose; `-m splash` chooses SPLASH (omit it to be asked).
    """)
    return


@app.cell(hide_code=True)
def _(sh):
    setup = sh("catena init -m splash")
    setup
    return (setup,)


@app.cell(hide_code=True)
def _(setup, show_toml, workdir):
    assert setup
    config_path = workdir / "config.toml"

    show_toml(config_path, "This is the `config.toml` it wrote:")
    return (config_path,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    - `[splash]`: the model, with its settings at their defaults.
    - `[inputs]`: the file to read, and every variable SPLASH needs.
    - `[outputs]`: the results to write, and where.
    - Each variable becomes a node of the same name: `temperature` is read into the node SPLASH's `temperature` input reads.
    - Paths are placeholders, relative to the config.
    - Every section: catena's [configuration reference](https://nerc-ceh.github.io/catena/reference/configuration.html).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Step 2: Edit the config

    - Under `[outputs]`, keep only `"soil_moisture"` in `vars`, and set `path = "outputs/daily.nc"`.
    - Leave the input path, `inputs.nc`: Step 3 writes it.
    - The notebook makes the edit for you; the file is now:
    """)
    return


@app.cell(hide_code=True)
def _(catena, config_path, show_toml, tomllib):
    _config = tomllib.loads(config_path.read_text())
    _config["outputs"] = {"path": "outputs/daily.nc", "vars": ["soil_moisture"]}
    config_path.write_text(catena.config.Config(_config).dumps())
    trimmed = True
    show_toml(config_path)
    return (trimmed,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Step 3: Generate synthetic data

    - `viresco.testing` makes up plausible values, in the right units, for every input the config names.
    - `grid=(1, 1)` is a single cell; `seed` makes it reproducible.

    /// admonition | SPLASH needs a full calendar year
        type: note

    The default start date is in a leap year, so `n_days=365` fails with "Cannot equilibrate - less than one year of data". Use two years or more.
    ///
    """)
    return


@app.cell
def _(catena, config_path, trimmed):
    assert trimmed
    from viresco.testing.data_gen import generate_synthetic_data

    generate_synthetic_data(
        catena.load_config(config_path), grid=(1, 1), n_days=730, seed=42
    )
    data_gen = True
    return (data_gen,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Step 4: Check the pipeline

    A dry run checks the config, the inputs, every node's inputs, the units and the outputs, without running the model.
    Run it whenever you change the config.

    /// tip | From Python
    `catena.dry_run("config.toml")`, which returns a report of each stage.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(data_gen, sh):
    assert data_gen
    dry_run = sh("catena run config.toml --dry-run")
    dry_run
    return (dry_run,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Step 5: Draw the pipeline

    - `catena graph` draws the pipeline's graph; it needs [Graphviz](https://graphviz.org/download/).
    - `--png` writes `pipeline.png`, beside its source, `pipeline.dot`.

    /// tip | From Python
    `catena.build_graph("config.toml")`, which a notebook displays as it is.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(dry_run, sh):
    assert dry_run
    graph = sh("catena graph --png config.toml")
    graph
    return (graph,)


@app.cell(hide_code=True)
def _(graph, mo, workdir):
    assert graph
    mo.image(workdir / "pipeline.png")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    - Dashed box: the inputs. Note: SPLASH's settings. Blue boxes: SPLASH, and the node that sets its starting soil moisture.
    - Right: everything SPLASH computes; the output the config asks for, `soil_moisture`, is outlined.
    - Each node shows its unit: what the dry run checked.

    ### Step 6: Run the pipeline

    - `catena run` writes soil moisture to `outputs/daily.nc`.
    - The file's attributes hold the config that made it, and its hash.

    /// tip | From Python
    `catena.run("config.toml")`, which also returns the results in memory.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(dry_run, sh):
    assert dry_run
    run = sh("catena run config.toml")
    run
    return (run,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Part 2: In Python

    The output is an ordinary NetCDF file; [xarray](https://xarray.dev) reads it as it is.
    """)
    return


@app.cell
def _(run, workdir, xr):
    assert run
    results = xr.load_dataset(workdir / "outputs" / "daily.nc")
    results
    return (results,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <!-- stub: one line on what the plot shows (fills to capacity each winter, dries each summer). -->
    """)
    return


@app.cell
def _(plt, results):
    _fig, _ax = plt.subplots(figsize=(10, 3))
    results["soil_moisture"].squeeze().plot(ax=_ax, color="k", lw=1)
    _ax.set(title="", ylabel="Soil moisture (mm)")
    _fig.tight_layout()
    _fig
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Next steps

    - [Running on your own data](own-data.md): point the inputs at your files.
    - [My first pipeline](../recipes/my_first_pipeline.md): SPLASH on real data from a COSMOS-UK site, with nodes of your own.
    - [Combining models](combining-models.md): more than one model, at different frequencies.
    - [Models](../models/index.md): what each model does and needs.
    - catena: [contracts](https://nerc-ceh.github.io/catena/concepts/contracts.html) (what the checks catch) and [scale up](https://nerc-ceh.github.io/catena/guides/run/scale-up.html) (caching, blocking, parallel runs).
    """)
    return


if __name__ == "__main__":
    app.run()
