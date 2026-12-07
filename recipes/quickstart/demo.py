# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "ukceh-viresco==0.8.0",
#   "ukceh-catena",
#   "marimo",
# ]
#
# [tool.uv.sources]
# ukceh-viresco = { path = "../.." }
# ukceh-catena = { git = "https://github.com/NERC-CEH/catena", tag = "v0.5.0rc1" }
#
# [tool.marimo-md-export]
# output = "docs/guides/quickstart.md"
#
# [tool.marimo-md-export.frontmatter]
# icon = "lucide/square-terminal"
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium", app_title="Quickstart: command line")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Quickstart: command line

    <!-- stub: what this guide gets you, in a sentence: from an empty directory to SPLASH results, without writing any Python. -->

    - Builds and runs a one-model pipeline (SPLASH: soil moisture, evapotranspiration, runoff) on synthetic data; no data of your own needed.
    - Each step is one command, run from the pipeline's directory; type the line after the `$`.
    - [Quickstart: Python](quickstart-python.md) picks up from the files this one leaves.
    - This page is a [marimo](https://marimo.io) notebook, [`recipes/quickstart/demo.py`](https://github.com/SatTerC/viresco/tree/main/recipes/quickstart/demo.py), which runs the commands in `my_pipeline/` beside it. To run it yourself, with [uv](https://docs.astral.sh/uv/):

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

    return (
        Path,
        catena,
        mo,
        os,
        shlex,
        shutil,
        subprocess,
        sys,
        tomllib,
    )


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
    ## Generate a config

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
    ## Edit the config

    - Under `[outputs]`, keep only `"soil_moisture"` in `vars`, and set `path = "outputs/daily.nc"`.
    - Leave the input path, `inputs.nc`: the next step downloads it.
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
    ## Download the input data

    - Two years of synthetic daily data for one cell, with every variable SPLASH reads, in the units it declares.
    - Saved as `inputs.nc`, the path the config already gives.
    - [Synthetic data](../contributing/synthetic-data.md) says how it was made, and how to make more.
    """)
    return


@app.cell(hide_code=True)
def _(mo, shutil, trimmed, workdir):
    assert trimmed
    # The guide shows the download; the notebook copies the same file from beside
    # it, so it runs offline and on versions not yet tagged.
    data_url = (
        "https://github.com/SatTerC/viresco/raw/v0.8.0/recipes/quickstart/inputs.nc"
    )
    shutil.copy(workdir.parent / "inputs.nc", workdir / "inputs.nc")
    data_gen = True
    mo.md(f"```console\n$ curl -LO {data_url}\n```")
    return (data_gen,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Check the pipeline

    A dry run checks the config, the inputs, every node's inputs, the units and the outputs, without running the model.
    Run it whenever you change the config.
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
    ## Draw the pipeline

    - `catena graph` draws the pipeline's graph; it needs [Graphviz](https://graphviz.org/download/).
    - `--png` writes `pipeline.png`, beside its source, `pipeline.dot`.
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

    ## Run the pipeline

    - `catena run` writes soil moisture to `outputs/daily.nc`, an ordinary netCDF file.
    - The file's attributes hold the config that made it, and its hash.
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
    ## Next steps

    - [Quickstart: Python](quickstart-python.md): the same pipeline from Python, then a parameter sweep.
    - [Running on your own data](own-data.md): point the inputs at your files.
    - [Combining models](combining-models.md): more than one model, at different frequencies.
    - [Models](../models/index.md): what each model does and needs.
    - catena: [CLI reference](https://nerc-ceh.github.io/catena/reference/cli.html), and [scale up](https://nerc-ceh.github.io/catena/guides/run/scale-up.html) for caching, blocking and parallel runs.
    """)
    return


if __name__ == "__main__":
    app.run()
