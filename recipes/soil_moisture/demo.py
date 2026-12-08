# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo",
#     "matplotlib==3.10.9",
#     "numpy==2.4.4",
#     "ukceh-viresco @ git+https://github.com/SatTerC/viresco@v0.9.0rc1",
#     "ukceh-catena",
#     "scipy==1.17.1",
#     "xarray==2026.4.0",
#     "xarray-annotated",
#     "xharvest[cosmos]",
# ]
#
# [tool.uv.sources]
# ukceh-catena = { git = "https://github.com/NERC-CEH/catena", rev = "v0.5.0rc1" }
# xharvest = { git = "https://github.com/NERC-CEH/xharvest", branch = "main" }
#
# [tool.marimo-md-export]
# output = "docs/recipes/soil_moisture.md"
# overflow = "scroll"
# ///
# ruff: noqa: B018, E501, F841, RUF001, RUF003, RUF100

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium", app_title="Soil moisture calibration")


@app.cell
def _():
    from pathlib import Path

    import catena
    import marimo as mo
    import matplotlib.pyplot as plt
    import numpy as np
    import xarray as xr
    from scipy.optimize import OptimizeResult, minimize

    recipe_dir = Path(__file__).parent
    config_path = recipe_dir / "config.toml"
    nodes_path = recipe_dir / "nodes.py"
    (recipe_dir / "results").mkdir(exist_ok=True)
    return (
        OptimizeResult,
        catena,
        config_path,
        minimize,
        mo,
        nodes_path,
        np,
        plt,
        recipe_dir,
        xr,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Calibrating SPLASH against COSMOS-UK soil moisture

    <!-- stub: what this recipe shows, and why calibrate max_soil_moisture. -->

    - Calibrates SPLASH's `max_soil_moisture` against daily soil moisture at a [COSMOS-UK](https://cosmos.ceh.ac.uk) site, driven by the site's own meteorology.
    - First by minimising a misfit with scipy, then by sampling a posterior with Metropolis-Hastings.

    | File | Contents |
    |---|---|
    | `config.toml` | The pipeline, from the COSMOS-UK file to SPLASH's soil moisture |
    | `nodes.py` | Nodes turning COSMOS-UK's measurements into SPLASH's forcing |
    | `data/cosmos.nc` | Two years of daily data at Chimney Meadows, Oxfordshire (lowland grassland), including the dry summer of 2022 |
    | `demo.py` | This notebook |

    The recipe is [`recipes/soil_moisture`](https://github.com/SatTerC/viresco/tree/main/recipes/soil_moisture). To run it:

    ```sh
    git clone https://github.com/SatTerC/viresco.git
    marimo edit --sandbox viresco/recipes/soil_moisture/demo.py
    ```

    /// tip | From a terminal
    These made `data/cosmos.nc`; [My first pipeline](my_first_pipeline.md) says how to install xharvest.

    ```sh
    xharvest cosmos fetch CHIMN --start 2021-01-01 --end 2022-12-31 \
      --parameter cosmos_vwc --parameter precip --parameter snow \
      --parameter swin --parameter ta --out data/raw
    xharvest cosmos standardise data/raw/CHIMN_1D_20210101_20221231.json --out data/cosmos.nc
    ```
    ///

    COSMOS-UK data is under the [Open Government Licence](http://www.nationalarchives.gov.uk/doc/open-government-licence); [xharvest's docs](https://nerc-ceh.github.io/xharvest/providers/cosmos-uk/#citing-the-data) say how to cite it.
    """)
    return


@app.cell(hide_code=True)
def _(config_path, mo):
    mo.md(f"""
    ## The pipeline

    - The file has `time` and `site` dimensions; the models take whatever dimensions the data has.
    - `[inputs.cosmos]`: the file's variable names, with `suffix = ""`.
    - `[inputs.site]`: `latitude` and `elevation`, which are per-site coordinates in the file.
    - `[soil_moisture_nodes]`: imports `nodes.py`, and sets `max_soil_moisture` until the calibration overrides it.
    - `[splash]`: `sunshine_fraction_method = "shortwave"` recovers sunshine fraction from shortwave radiation.
    - `[cosmos]`: no `_import_path`, since xharvest registers its nodes under that name. Its [`cosmos_vwc_snow_masked`](https://nerc-ceh.github.io/xharvest/providers/cosmos-uk/#xharvest.cosmos.nodes.cosmos_vwc_snow_masked) drops days when snow corrupts the COSMOS signal.

    ```toml
    {config_path.read_text()}
    ```
    """)
    return


@app.cell(hide_code=True)
def _(mo, nodes_path):
    mo.md(rf"""
    ## The nodes

    - Each turns one COSMOS-UK variable into a gap-free SPLASH input, in SPLASH's unit.
    - `shortwave_radiation` stands in for the sunshine fraction COSMOS-UK doesn't measure ([SPLASH](../models/splash.md#sunshine-fraction-from-measured-radiation)).

    ```python
    {nodes_path.read_text()}
    ```
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The DAG
    """)
    return


@app.cell
def _(catena, config_path):
    catena.build_graph(config_path)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Validate, then run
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
    results = run.outputs["soil_moisture"].isel(site=0)
    dates = results.indexes["time"]
    observations = results["cosmos_vwc_snow_masked"].values
    default_soil_moisture = results["soil_moisture"].values
    n_observed = int(results["cosmos_vwc_snow_masked"].count())
    results
    return dates, default_soil_moisture, n_observed, observations


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Observations

    COSMOS-UK's daily volumetric water content, snow days masked, against SPLASH's soil moisture at the starting `max_soil_moisture`.
    """)
    return


@app.cell
def _(catena, config_path):
    config = catena.load_config(config_path)
    default_max_soil_moisture = config.driver_config["initial_max_soil_moisture"]
    return config, default_max_soil_moisture


@app.cell
def _(
    dates,
    default_max_soil_moisture,
    default_soil_moisture,
    observations,
    plt,
):
    # @output: fig-observations
    _fig, _ax = plt.subplots(figsize=(12, 4))
    _ax.plot(dates, observations, color="k", lw=1, label="Observations")
    _ax.set_ylabel("COSMOS volumetric water content (%)")
    _twin = _ax.twinx()
    _twin.plot(
        dates,
        default_soil_moisture,
        color="tab:blue",
        lw=1,
        label=f"SPLASH, max_soil_moisture = {default_max_soil_moisture:.0f} mm",
    )
    _twin.set_ylabel("SPLASH soil moisture (mm)", color="tab:blue")
    _fig.legend(loc="lower left", bbox_to_anchor=(0.06, 0.12))
    _fig.tight_layout()
    _fig
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Running the pipeline from Python

    - The calibration runs SPLASH hundreds of times.
    - It builds the driver once, and passes each trial value as an override of the `max_soil_moisture` node, so nothing upstream of SPLASH is recomputed.
    """)
    return


@app.cell
def _(catena, config, xr):
    driver = catena.build_driver(
        modules=config.modules,
        config=config.driver_config,
        node_specs=config.node_specs,
        base=config.base,
        registered=config.registered_modules,
    )
    inputs = catena.load_inputs(config.input_specs)
    forcing = driver.execute(
        ["sunshine_fraction", "precipitation", "temperature"],
        inputs=inputs,
    )

    def simulate(max_soil_moisture):
        """Run SPLASH with a uniform `max_soil_moisture`, returning the one site."""
        capacity = xr.DataArray(float(max_soil_moisture), attrs={"units": "mm"})
        outputs = driver.execute(
            ["soil_moisture"],
            inputs=inputs,
            overrides={**forcing, "max_soil_moisture": capacity},
        )
        return outputs["soil_moisture"].isel(site=0).values

    return (simulate,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The objective function

    - SPLASH's $W$: plant-available water in a bucket of capacity $W_m$ (`max_soil_moisture`), in mm.
    - A COSMOS probe's $\theta$: volumetric water content of the top 10–30 cm, which never drains to zero, over a depth that varies with wetness.
    - Rather than assume a depth and residual content, fit $\theta \approx a + b\,W$ by least squares for each trial $W_m$.
    - What remains to calibrate is the *shape* of the curve, which $W_m$ sets through when the bucket overflows and how fast it supplies evaporation.
    - Objective: the mean squared residual of that fit, over days with an observation.
    """)
    return


@app.cell
def _(np, observations, simulate):
    def fit_linear_map(modelled):
        """Fit `observations ≈ a + b * modelled` on the observed days.

        Returns the coefficients `(a, b)` and the mean squared residual.
        """
        observed = ~np.isnan(observations)
        design = np.column_stack([np.ones(observed.sum()), modelled[observed]])
        coefficients, *_ = np.linalg.lstsq(design, observations[observed])
        residuals = observations[observed] - design @ coefficients
        return coefficients, np.mean(residuals**2)

    def objective_function(params):
        return fit_linear_map(simulate(params[0]))[1]

    return fit_linear_map, objective_function


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Parameter optimisation
    """)
    return


@app.cell
def _(OptimizeResult, minimize, objective_function):
    prior_low, prior_high = 50.0, 500.0
    optimisation_history = []

    def logging_callback(intermediate_result: OptimizeResult) -> None:
        """A Callback to log the parameters and objective function at each iteration."""
        optimisation_history.append(
            [float(intermediate_result.x[0]), intermediate_result.fun]
        )

    optimisation_result = minimize(
        fun=objective_function,
        x0=[100.0],
        method="Nelder-Mead",
        bounds=[(prior_low, prior_high)],
        callback=logging_callback,
        options={"xatol": 0.01, "fatol": 1e-6, "maxiter": 200},
    )
    return optimisation_history, optimisation_result, prior_high, prior_low


@app.cell
def _(np, optimisation_history, plt):
    # @output: fig-optim
    _x, _f = np.array(optimisation_history).T

    _fig, _axes = plt.subplots(1, 2, figsize=(12, 4))

    _axes[0].plot(_f, marker="o")
    _axes[0].set_xlabel("Iteration")
    _axes[0].set_ylabel("Mean squared residual")
    _axes[0].set_title("Objective Function Convergence")
    _axes[0].grid(True)

    _axes[1].plot(_x, marker="o")
    _axes[1].set_xlabel("Iteration")
    _axes[1].set_ylabel("max_soil_moisture (mm)")
    _axes[1].set_title("Parameter Evolution")
    _axes[1].grid(True)

    _fig.tight_layout()
    _fig
    return


@app.cell
def _(fit_linear_map, mo, optimisation_result, simulate):
    best_max_soil_moisture = float(optimisation_result.x[0])
    best_modelled = simulate(best_max_soil_moisture)
    (best_a, best_b), _ = fit_linear_map(best_modelled)

    mo.md(
        "### Optimisation results\n\n"
        f"**Optimised max_soil_moisture:** {best_max_soil_moisture:.2f} mm\n\n"
        f"**Linear map:** a = {best_a:.3g}, b = {best_b:.3g}\n\n"
        f"**Mean squared residual:** {optimisation_result.fun:.4g}"
    )
    return best_a, best_b, best_max_soil_moisture, best_modelled


@app.cell
def _(
    best_a,
    best_b,
    best_max_soil_moisture,
    best_modelled,
    dates,
    observations,
    plt,
):
    # @output: fig-fit
    _fig, _ax = plt.subplots(figsize=(12, 4))
    _ax.plot(dates, observations, color="k", lw=1, label="Observations")
    _ax.plot(
        dates,
        best_a + best_b * best_modelled,
        color="tab:orange",
        lw=1.5,
        label=f"a + b·W, max_soil_moisture = {best_max_soil_moisture:.0f} mm",
    )
    _ax.set_ylabel("COSMOS volumetric water content (%)")
    _ax.set_title("Calibrated fit")
    _ax.legend()
    _ax.grid(True)
    _fig.tight_layout()
    _fig
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ---

    ## Bayesian inference

    <!-- stub: why a distribution rather than a point estimate. -->

    - Metropolis-Hastings samples a distribution over $W_m$.
    - Likelihood: Gaussian, σ = the RMS residual at the optimum.
    - Prior: uniform over the optimiser's bounds, so p(θ|y) ∝ p(y|θ) and the posterior mode is the optimum.
    - Proposal step: from the Laplace approximation, the curvature of the log posterior at the optimum by finite differences.
    - Caveat: residuals are treated as independent, but they are strongly autocorrelated (a missed wet spell stays missed), so this posterior is narrower than the data justify.
    """)
    return


@app.cell
def _(np, objective_function):
    def make_log_posterior(
        prior_low: float,
        prior_high: float,
        likelihood_sigma: float,
        n_observed: int,
    ):
        π = np.pi
        σ = likelihood_sigma
        N = n_observed

        def log_likelihood(params):
            """Logarithm of a Gaussian likelihood function."""
            mse = objective_function(params)
            return -(N / (2 * σ**2)) * mse - (N / 2) * np.log(2 * π * σ**2)

        def log_prior(params):
            if prior_low <= params[0] <= prior_high:
                return 0.0
            return -np.inf

        def log_posterior(params):
            lp = log_prior(params)
            if np.isneginf(lp):
                return lp
            return lp + log_likelihood(params)

        return log_posterior

    return (make_log_posterior,)


@app.cell
def _(
    best_max_soil_moisture,
    make_log_posterior,
    n_observed,
    np,
    optimisation_result,
    prior_high,
    prior_low,
):
    log_posterior = make_log_posterior(
        prior_low=prior_low,
        prior_high=prior_high,
        likelihood_sigma=float(np.sqrt(optimisation_result.fun)),
        n_observed=n_observed,
    )

    # Laplace approximation: posterior standard deviation from the curvature at the mode.
    _h = 0.02 * best_max_soil_moisture
    _lp = [log_posterior([best_max_soil_moisture + k * _h]) for k in (-1, 0, 1)]
    _curvature = (_lp[0] - 2 * _lp[1] + _lp[2]) / _h**2
    laplace_sd = float(1 / np.sqrt(-_curvature))
    laplace_sd
    return laplace_sd, log_posterior


@app.cell
def _(best_max_soil_moisture, laplace_sd, log_posterior, np):
    # @output: acceptance
    _rng = np.random.default_rng(0)
    step_size = 2 * laplace_sd
    n_iterations = 200
    burn_in = 100

    # Warm-start from the optimum
    current = best_max_soil_moisture
    mcmc_history = [current]
    accepted = 0
    current_log_post = log_posterior([current])

    for i in range(burn_in + n_iterations):
        proposed = current + _rng.uniform(-step_size, step_size)

        proposed_log_post = log_posterior([proposed])
        log_acceptance_prob = proposed_log_post - current_log_post

        if np.log(_rng.uniform()) < log_acceptance_prob:
            current = proposed
            current_log_post = proposed_log_post

            if i >= burn_in:
                accepted += 1

        mcmc_history.append(current)

    acceptance_rate = accepted / n_iterations

    print(acceptance_rate)
    return burn_in, mcmc_history


@app.cell
def _(best_max_soil_moisture, burn_in, laplace_sd, mcmc_history, np, plt):
    # @output: fig-mcmc
    posterior_samples = mcmc_history[burn_in:]

    _fig, _axes = plt.subplots(1, 2, figsize=(12, 4))

    _axes[0].plot(mcmc_history)
    _axes[0].axvline(x=burn_in, color="r", linestyle="--", label=f"Burn-in ({burn_in})")
    _axes[0].set_xlabel("Iteration")
    _axes[0].set_ylabel("max_soil_moisture (mm)")
    _axes[0].set_title("MCMC History")
    _axes[0].grid(True)
    _axes[0].legend()

    _axes[1].hist(
        posterior_samples, bins=20, density=True, alpha=0.7, label="Posterior samples"
    )
    _x = np.linspace(min(posterior_samples), max(posterior_samples), 100)
    _axes[1].plot(
        _x,
        np.exp(-0.5 * ((_x - best_max_soil_moisture) / laplace_sd) ** 2)
        / (laplace_sd * np.sqrt(2 * np.pi)),
        "k--",
        label="Laplace approximation",
    )
    _axes[1].set_xlabel("max_soil_moisture (mm)")
    _axes[1].set_ylabel("Density")
    _axes[1].set_title("Posterior Distribution")
    _axes[1].grid(True)
    _axes[1].legend()

    _fig.tight_layout()
    _fig
    return


if __name__ == "__main__":
    app.run()
