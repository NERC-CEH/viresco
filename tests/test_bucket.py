"""Tests for the bucket (`viresco.models.bucket`).

There is no upstream package to loop over, so the reference is a scalar
transcription of the daily water balance, one cell and day at a time. The seam is
run through a catena driver (`seam.driver_seam`), which covers the node's
`extract_fields` and contracts as well as its `apply_ufunc` mapping.
"""

import inspect
import json
from pathlib import Path
from typing import ClassVar

import numpy as np
import pandas as pd
import pytest
import xarray as xr
from seam import SeamContract, driver_seam

from viresco.models.bucket import (
    BucketOut,
    bucket,
    bucket_field_capacity_fraction__constant,
    bucket_init_inputs__spinup,
)

MODULE = "viresco.models.bucket"
OUTPUTS = tuple(BucketOut.__annotations__)
run_bucket = driver_seam(MODULE, OUTPUTS)
PRESCRIBED = {"bucket_init_method": "prescribed"}

N_DAYS = 2 * 365
N_PIXELS = 3
DATES = pd.date_range("2021-01-01", periods=N_DAYS, freq="D")
PIXELS = np.arange(N_PIXELS)

SETTINGS = {
    name: p.default
    for name, p in inspect.signature(bucket).parameters.items()
    if p.kind is inspect.Parameter.KEYWORD_ONLY
}
DEFAULTS = {
    name.removeprefix("bucket_"): value
    for name, value in SETTINGS.items()
    if name != "bucket_spinup_years"
}
FIELD_CAPACITY_FRACTION = (
    inspect.signature(bucket_field_capacity_fraction__constant)
    .parameters["bucket_constant_field_capacity_fraction"]
    .default
)


def _temporal(values: np.ndarray, units: str, dates=DATES) -> xr.DataArray:
    return xr.DataArray(
        values,
        dims=["time", "pixel"],
        coords={"time": dates, "pixel": np.arange(values.shape[1])},
        attrs={"units": units},
    )


def _static(values, units: str) -> xr.DataArray:
    values = np.asarray(values, dtype=float)
    return xr.DataArray(
        values,
        dims=["pixel"],
        coords={"pixel": np.arange(values.size)},
        attrs={"units": units},
    )


def _forcing(n_days: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    season = np.sin(2 * np.pi * (np.arange(n_days)[:, None] - 80) / 365)
    wet = rng.uniform(0, 1, (n_days, N_PIXELS)) < np.array([0.6, 0.4, 0.5])
    rain = wet * rng.exponential(np.array([4.0, 2.5, 6.0]), (n_days, N_PIXELS))
    demand = np.clip(2.0 + 1.8 * season, 0.1, None) * np.array([1.0, 1.3, 0.8])
    return rain, demand


@pytest.fixture(scope="module")
def bucket_inputs() -> dict:
    """Seasonal drivers whose columns differ, on `(time, pixel)`."""
    rain, demand = _forcing(N_DAYS, np.random.default_rng(0))
    return dict(
        throughfall=_temporal(rain, "mm d-1"),
        residual_evaporative_demand=_temporal(demand, "mm d-1"),
        max_soil_moisture=_static([105.0, 56.0, 210.0], "mm"),
        initial_soil_moisture=_static([150.0, 20.0, 400.0], "mm"),
    )


def _bucket_scalar(
    rain, demand, field_capacity, initial, *, field_capacity_fraction,
    drainage_coefficient, max_runoff_fraction, runoff_exponent, stress_exponent,
    stress_reference,
):  # fmt: skip
    """The bucket for one cell, as lists over days."""
    full = field_capacity / field_capacity_fraction
    level = full if stress_reference == "full" else field_capacity
    s = min(max(initial, 0.0), full)
    out = {name: [] for name in OUTPUTS}
    for p, e_p in zip(rain, demand, strict=True):
        q_s = max_runoff_fraction * (s / full) ** runoff_exponent * p
        q_e = max(s + p - q_s - full, 0.0)
        s += p - q_s - q_e
        e_a = min(e_p * min(s / level, 1.0) ** stress_exponent, s)
        s -= e_a
        d = drainage_coefficient * max(s - field_capacity, 0.0)
        s -= d
        for name, value in zip(OUTPUTS, (s, e_a, q_s + q_e, d), strict=True):
            out[name].append(value)
    return out


def _reference_loop(inputs: dict, **settings) -> dict[str, np.ndarray]:
    result = {name: np.empty((N_DAYS, N_PIXELS)) for name in OUTPUTS}
    for i in range(N_PIXELS):
        cell = _bucket_scalar(
            inputs["throughfall"].values[:, i],
            inputs["residual_evaporative_demand"].values[:, i],
            float(inputs["max_soil_moisture"][i]),
            float(inputs["initial_soil_moisture"][i]),
            field_capacity_fraction=FIELD_CAPACITY_FRACTION,
            **(DEFAULTS | settings),
        )
        for name in OUTPUTS:
            result[name][:, i] = cell[name]
    return result


class TestBucketSeam(SeamContract):
    seam = staticmethod(run_bucket)
    outputs = OUTPUTS
    dates = DATES
    differs = "soil_moisture"
    module = MODULE
    node_config: ClassVar = PRESCRIBED
    cached_output = "soil_moisture"

    @pytest.fixture(scope="class")
    def seam_inputs(self, bucket_inputs):
        return {**bucket_inputs, **PRESCRIBED}

    @pytest.fixture(scope="class")
    def reference(self, bucket_inputs):
        return _reference_loop(bucket_inputs)

    @pytest.fixture
    def node_inputs(self, bucket_inputs):
        return bucket_inputs


def _full(inputs: dict) -> xr.DataArray:
    return inputs["max_soil_moisture"] / FIELD_CAPACITY_FRACTION


def test_water_balance_closes(bucket_inputs):
    """Throughfall is the change in store plus every loss, over the record."""
    result = run_bucket(**bucket_inputs, **PRESCRIBED)
    initial = np.minimum(bucket_inputs["initial_soil_moisture"], _full(bucket_inputs))
    gained = bucket_inputs["throughfall"].sum("time")
    stored = result["soil_moisture"].isel(time=-1) - initial
    lost = sum(
        result[name].sum("time")
        for name in ("actual_evapotranspiration", "runoff", "drainage")
    )
    np.testing.assert_allclose(gained, stored + lost)


def test_store_stays_within_the_full_store(bucket_inputs):
    store = run_bucket(**bucket_inputs, **PRESCRIBED)["soil_moisture"]
    assert (store >= 0).all()
    assert (store <= _full(bucket_inputs) * (1 + 1e-12)).all()


def test_drainage_only_above_field_capacity(bucket_inputs):
    """A store that drained ends the day at or above field capacity."""
    result = run_bucket(**bucket_inputs, **PRESCRIBED)
    drained = result["drainage"] > 0
    assert drained.any()
    assert (
        result["soil_moisture"].where(drained) >= bucket_inputs["max_soil_moisture"]
    ).sum() == drained.sum()


def test_reproduces_the_store_sized_by_capacity():
    """Field capacity at 0.7 of a capacity gives the pre-change bucket's numbers.

    The fixture holds the outputs of the bucket before it was measured from
    field capacity (commit 77ad6d6), when `max_soil_moisture` was the whole
    store and drainage began at 0.7 of it. That bucket was not verified
    scientifically: this checks only that nothing changed unintentionally.
    Delete the test and the fixture with the first deliberate change to the
    bucket's numbers.
    """
    fixture = json.loads(
        (Path(__file__).parent / "data" / "bucket_77ad6d6.json").read_text()
    )
    old = fixture["settings"]
    assert old["field_capacity_fraction"] == FIELD_CAPACITY_FRACTION
    assert DEFAULTS["stress_reference"] == "full"
    assert {k: v for k, v in old.items() if k != "field_capacity_fraction"} == {
        k: v for k, v in DEFAULTS.items() if k != "stress_reference"
    }
    given = fixture["inputs"]
    dates = pd.date_range("2021-01-01", periods=len(given["precipitation"][0]))
    result = run_bucket(
        throughfall=_temporal(np.array(given["precipitation"]).T, "mm d-1", dates),
        residual_evaporative_demand=_temporal(
            np.array(given["potential_evapotranspiration"]).T, "mm d-1", dates
        ),
        max_soil_moisture=_static(
            FIELD_CAPACITY_FRACTION * np.array(given["max_soil_moisture"]), "mm"
        ),
        initial_soil_moisture=_static(given["initial_soil_moisture"], "mm"),
        **PRESCRIBED,
    )
    for name, expected in fixture["outputs"].items():
        np.testing.assert_allclose(
            result[name].transpose("pixel", "time").values,
            expected,
            rtol=1e-12,
            atol=1e-12,
            err_msg=name,
        )


def _drop_initial(inputs: dict) -> dict:
    return {k: v for k, v in inputs.items() if k != "initial_soil_moisture"}


def test_stress_referred_to_field_capacity_matches_the_scalar_bucket(bucket_inputs):
    result = run_bucket(
        **bucket_inputs, **PRESCRIBED, bucket_stress_reference="field_capacity"
    )
    reference = _reference_loop(bucket_inputs, stress_reference="field_capacity")
    for name in OUTPUTS:
        np.testing.assert_allclose(result[name].values, reference[name])


def test_no_stress_above_field_capacity_when_referred_to_it(bucket_inputs):
    """Evapotranspiration meets demand on days the store stays above S_fc."""
    result = run_bucket(
        **bucket_inputs, **PRESCRIBED, bucket_stress_reference="field_capacity"
    )
    demand = bucket_inputs["residual_evaporative_demand"]
    above = result["soil_moisture"] > bucket_inputs["max_soil_moisture"]
    assert above.any()
    np.testing.assert_allclose(
        result["actual_evapotranspiration"].where(above).dropna("time", how="all"),
        demand.where(above).dropna("time", how="all"),
    )


def test_unknown_stress_reference_raises(bucket_inputs):
    with pytest.raises(ValueError, match="bucket_stress_reference"):
        run_bucket(**bucket_inputs, **PRESCRIBED, bucket_stress_reference="wilting")


def test_spinup_is_the_default_and_needs_no_initial_state(bucket_inputs):
    result = run_bucket(**_drop_initial(bucket_inputs))
    assert set(result) == set(OUTPUTS)


def test_spinup_starts_from_the_first_year_cycled_from_field_capacity(bucket_inputs):
    """One spin-up year is a prescribed start at day 365 of a run from capacity."""
    inputs = _drop_initial(bucket_inputs)
    from_capacity = run_bucket(**inputs, bucket_spinup_years=0)["soil_moisture"]
    spun = run_bucket(**inputs, bucket_spinup_years=1)
    prescribed = run_bucket(
        **inputs,
        initial_soil_moisture=from_capacity.isel(time=364, drop=True),
        **PRESCRIBED,
    )
    for name in OUTPUTS:
        np.testing.assert_allclose(spun[name], prescribed[name], err_msg=name)


def test_zero_spinup_years_starts_at_field_capacity(bucket_inputs):
    inputs = _drop_initial(bucket_inputs)
    zero = run_bucket(**inputs, bucket_spinup_years=0)
    prescribed = run_bucket(
        **inputs, initial_soil_moisture=inputs["max_soil_moisture"], **PRESCRIBED
    )
    np.testing.assert_allclose(zero["soil_moisture"], prescribed["soil_moisture"])


def test_spinup_reaches_a_steady_annual_cycle():
    """Under forcing that repeats each year, the spun-up store repeats too."""
    rain, demand = _forcing(365, np.random.default_rng(1))
    inputs = dict(
        throughfall=_temporal(np.tile(rain, (2, 1)), "mm d-1"),
        residual_evaporative_demand=_temporal(np.tile(demand, (2, 1)), "mm d-1"),
        max_soil_moisture=_static([105.0, 56.0, 210.0], "mm"),
    )
    store = run_bucket(**inputs, bucket_spinup_years=20)["soil_moisture"]
    np.testing.assert_allclose(
        store.isel(time=slice(0, 365)).values,
        store.isel(time=slice(365, None)).values,
        rtol=1e-6,
    )


@pytest.mark.parametrize(
    "setting", ["bucket_drainage_coefficient", "bucket_max_runoff_fraction"]
)
def test_fraction_outside_unit_interval_raises(bucket_inputs, setting):
    with pytest.raises(ValueError, match=setting):
        run_bucket(**bucket_inputs, **PRESCRIBED, **{setting: 1.5})


def test_negative_spinup_years_raises(bucket_inputs):
    with pytest.raises(ValueError, match="bucket_spinup_years"):
        run_bucket(**_drop_initial(bucket_inputs), bucket_spinup_years=-1)


@pytest.mark.parametrize("fraction", [0.0, 1.5])
def test_field_capacity_fraction_outside_its_range_raises(fraction):
    with pytest.raises(ValueError, match="bucket_constant_field_capacity_fraction"):
        bucket_field_capacity_fraction__constant(
            bucket_constant_field_capacity_fraction=fraction
        )


def test_field_capacity_fraction_is_dimensionless():
    fraction = bucket_field_capacity_fraction__constant()
    assert fraction.dims == ()
    assert fraction.attrs["units"] == "1"
    assert float(fraction) == FIELD_CAPACITY_FRACTION


def test_unknown_selector_values_raise():
    with pytest.raises(ValueError, match="bucket_field_capacity_from"):
        bucket_field_capacity_fraction__constant(bucket_field_capacity_from="clay")
    with pytest.raises(ValueError, match="bucket_init_method"):
        bucket_init_inputs__spinup(bucket_init_method="prescibed")


PIPELINE = """\
[crop_coefficient]

[interception]

[bucket]

[couplings]
volumetric_water_content_from = "bucket"

[inputs.daily]
path = "inputs/daily.nc"
suffix = ""
vars = ["precipitation", "reference_evapotranspiration"]

[inputs.static]
path = "inputs/static.nc"
suffix = ""
vars = ["max_soil_moisture"]

[outputs.daily]
path = "outputs/daily.nc"
suffix = ""
vars = [
    "soil_moisture", "actual_evapotranspiration", "runoff", "drainage",
    "volumetric_water_content",
]
"""


def _run_pipeline(tmp_path, monkeypatch):
    from catena import load_config
    from catena.cli.app import app
    from typer.testing import CliRunner

    from viresco.testing.data_gen import generate_synthetic_data

    config = tmp_path / "config.toml"
    config.write_text(PIPELINE)
    (tmp_path / "outputs").mkdir()
    monkeypatch.chdir(tmp_path)
    generate_synthetic_data(load_config(config), grid=(2, 2), n_days=730)
    return CliRunner().invoke(app, ["run", str(config)])


def test_reference_evapotranspiration_drives_the_bucket_through_catena(
    tmp_path, monkeypatch
):
    """ET0 from data, crop evapotranspiration, interception, bucket, coupling."""
    result = _run_pipeline(tmp_path, monkeypatch)
    assert result.exit_code == 0, result.output
    outputs = xr.open_dataset(tmp_path / "outputs" / "daily.nc")
    for name, values in outputs.data_vars.items():
        assert np.isfinite(values.values).all(), name
    assert (outputs["actual_evapotranspiration"] > 0).any()
    assert (outputs["volumetric_water_content"] <= 0.45 + 1e-12).all()


def test_the_bucket_and_splash_are_refused_together():
    """Both define `soil_moisture` and the other outputs, so Hamilton refuses."""
    from catena import build_driver

    with pytest.raises(ValueError, match="more than once"):
        build_driver([MODULE, "viresco.models.splash"], {})
