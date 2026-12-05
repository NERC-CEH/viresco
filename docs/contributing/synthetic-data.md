---
title: Synthetic data
icon: lucide/flask-conical
---

# Synthetic data

<!-- stub: why viresco fabricates inputs: so every model runs in the tests, and a new one can be developed before it has real data. -->

## What runs without you

- `tests/test_model_conformance.py` writes a config for each registered model, fills its inputs with synthetic data, and runs the model, once per `@config.when` variant.
- A new model is covered as soon as it is registered.
- The run checks the model runs, not that the output is plausible: look at it once.

## Generating data yourself

To try a model, or several together, before you have real data:

```python
from catena import load_config
from viresco.testing import generate_config
from viresco.testing.data_gen import generate_synthetic_data

paths = {
    f"{kind}_{label}": f"{kind}/{label}.nc"
    for kind in ("inputs", "outputs")
    for label in ("daily", "weekly", "monthly", "static")
}
generate_config(["splash", "pmodel", "sgam"], [], paths).dump("config.toml")
generate_synthetic_data(load_config("config.toml"), grid=(4, 4), n_days=730)
```

- `generate_config` adds the `[couplings]` keys and `[[resample]]` entries between the models, which `catena init` leaves out.
- `generate_synthetic_data` works on any config that lists its input variables, including one from `catena init`; `recipes/quickstart/make_data.py` made the quickstart's data this way.
- Each variable draws from its own random stream, so its values don't depend on what else the config asks for.
- SPLASH needs at least a full calendar year; use two.

::: viresco.testing.data_gen.generate.generate_synthetic_data
    options:
      heading_level: 3
      show_root_full_path: false

::: viresco.testing.config_gen.generate_config
    options:
      heading_level: 3
      show_root_full_path: false

## Adding a variable

- A variable with no row still generates: noise inferred from its name (`fallback.py`), labelled with the unit the consuming node declares.
- Add a row only where the structure matters: the model responds to seasonality, another variable derives from it, or two must keep an order (Tmax above Tmin).
- A row is a module-level `Var` in `src/viresco/testing/data_gen/daily.py` or `static.py`, with a docstring saying why it is generated that way:

```python
max_soil_moisture = Var(
    "mm",
    "maximum soil moisture",
    lambda g: 300.0 - 0.2 * g.static("elevation"),
    bounds=(100.0, 300.0),
)
"""Bucket capacity, falling with elevation."""
```

- The lambda gets a context, `g`: the grid (`g.lat`, `g.lat_norm`), random draws (`g.uniform`, `g.normal`, `g.ar1`), the seasonal cycle (`g.cycle`), and other variables (`g.daily(name)`, `g.static(name)`).
- Return anything that broadcasts to `(n_days, n_pixels)`, or `(n_pixels,)` for static.
- State physical limits in `bounds`, not inside the lambda.

::: viresco.testing.data_gen.spec.Var
    options:
      heading_level: 3
      show_root_full_path: false

::: viresco.testing.data_gen.spec.DailyCtx
    options:
      heading_level: 3
      show_root_full_path: false
      inherited_members: true

::: viresco.testing.data_gen.spec.StaticCtx
    options:
      heading_level: 3
      show_root_full_path: false
      inherited_members: true

## Variables with a row

--8<-- "docs_tools/_generated/synthetic.md"
