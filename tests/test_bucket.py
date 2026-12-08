"""Tests for the bucket (`viresco.models.bucket`).

There is no upstream package to loop over, so the reference is a scalar
transcription of the daily water balance, one cell and day at a time. The seam is
run through a catena driver (`seam.driver_seam`), which covers the node's
`extract_fields` and contracts as well as its `apply_ufunc` mapping.
"""

import inspect
from typing import ClassVar

import numpy as np
import pandas as pd
import pytest
import xarray as xr
from seam import SeamContract, driver_seam

from viresco.models.bucket import BucketOut, bucket

MODULE = "viresco.models.bucket"
OUTPUTS = tuple(BucketOut.__annotations__)
run_bucket = driver_seam(MODULE, OUTPUTS)

N_DAYS = 2 * 365
N_PIXELS = 3
DATES = pd.date_range("2021-01-01", periods=N_DAYS, freq="D")
PIXELS = np.arange(N_PIXELS)

SETTINGS = {
    name: p.default
    for name, p in inspect.signature(bucket).parameters.items()
    if p.kind is inspect.Parameter.KEYWORD_ONLY
}
DEFAULTS = {name.removeprefix("bucket_"): value for name, value in SETTINGS.items()}


def _temporal(values: np.ndarray, units: str) -> xr.DataArray:
    return xr.DataArray(
        values,
        dims=["time", "pixel"],
        coords={"time": DATES, "pixel": PIXELS},
        attrs={"units": units},
    )


def _static(values, units: str) -> xr.DataArray:
    return xr.DataArray(
        np.asarray(values, dtype=float),
        dims=["pixel"],
        coords={"pixel": PIXELS},
        attrs={"units": units},
    )


@pytest.fixture(scope="module")
def bucket_inputs() -> dict:
    """Seasonal drivers whose columns differ, on `(time, pixel)`."""
    rng = np.random.default_rng(0)
    season = np.sin(2 * np.pi * (np.arange(N_DAYS)[:, None] - 80) / 365)
    wet = rng.uniform(0, 1, (N_DAYS, N_PIXELS)) < np.array([0.6, 0.4, 0.5])
    rain = wet * rng.exponential(np.array([4.0, 2.5, 6.0]), (N_DAYS, N_PIXELS))
    pet = np.clip(2.0 + 1.8 * season, 0.1, None) * np.array([1.0, 1.3, 0.8])
    return dict(
        precipitation=_temporal(rain, "mm d-1"),
        potential_evapotranspiration=_temporal(pet, "mm d-1"),
        max_soil_moisture=_static([150.0, 80.0, 300.0], "mm"),
        initial_soil_moisture=_static([150.0, 20.0, 400.0], "mm"),
    )


def _bucket_scalar(
    rain, pet, capacity, initial, *, drainage_coefficient,
    field_capacity_fraction, max_runoff_fraction, runoff_exponent,
    stress_exponent,
):  # fmt: skip
    """The bucket for one cell, as lists over days."""
    s = min(max(initial, 0.0), capacity)
    out = {name: [] for name in OUTPUTS}
    for p, e_p in zip(rain, pet, strict=True):
        q_s = max_runoff_fraction * (s / capacity) ** runoff_exponent * p
        q_e = max(s + p - q_s - capacity, 0.0)
        s += p - q_s - q_e
        e_a = min(e_p * (s / capacity) ** stress_exponent, s)
        s -= e_a
        d = drainage_coefficient * max(s - field_capacity_fraction * capacity, 0.0)
        s -= d
        for name, value in zip(OUTPUTS, (s, e_a, q_s + q_e, d), strict=True):
            out[name].append(value)
    return out


def _reference_loop(inputs: dict) -> dict[str, np.ndarray]:
    result = {name: np.empty((N_DAYS, N_PIXELS)) for name in OUTPUTS}
    for i in range(N_PIXELS):
        cell = _bucket_scalar(
            inputs["precipitation"].values[:, i],
            inputs["potential_evapotranspiration"].values[:, i],
            float(inputs["max_soil_moisture"][i]),
            float(inputs["initial_soil_moisture"][i]),
            **DEFAULTS,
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
    node_config: ClassVar = {}
    cached_output = "soil_moisture"

    @pytest.fixture(scope="class")
    def seam_inputs(self, bucket_inputs):
        return bucket_inputs

    @pytest.fixture(scope="class")
    def reference(self, bucket_inputs):
        return _reference_loop(bucket_inputs)

    @pytest.fixture
    def node_inputs(self, bucket_inputs):
        return bucket_inputs


def test_water_balance_closes(bucket_inputs):
    """Precipitation is the change in store plus every loss, over the record."""
    result = run_bucket(**bucket_inputs)
    initial = np.minimum(
        bucket_inputs["initial_soil_moisture"], bucket_inputs["max_soil_moisture"]
    )
    gained = bucket_inputs["precipitation"].sum("time")
    stored = result["soil_moisture"].isel(time=-1) - initial
    lost = sum(
        result[name].sum("time")
        for name in ("actual_evapotranspiration", "runoff", "drainage")
    )
    np.testing.assert_allclose(gained, stored + lost)


def test_store_stays_within_capacity(bucket_inputs):
    store = run_bucket(**bucket_inputs)["soil_moisture"]
    assert (store >= 0).all()
    assert (store <= bucket_inputs["max_soil_moisture"]).all()


@pytest.mark.parametrize(
    "setting",
    [
        "bucket_drainage_coefficient",
        "bucket_field_capacity_fraction",
        "bucket_max_runoff_fraction",
    ],
)
def test_fraction_outside_unit_interval_raises(bucket_inputs, setting):
    with pytest.raises(ValueError, match=setting):
        bucket(**bucket_inputs, **{setting: 1.5})
