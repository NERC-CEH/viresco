"""Tests for `viresco.models.hargreaves`.

FAO-56 (Allen et al. 1998) prints no worked example of its equation 52, and the
original paper (Hargreaves and Samani 1985) was not consulted. The science is
pinned instead by a hand calculation from FAO-56's Example 8 value of
extraterrestrial radiation, and the seam by a scalar transcription of FAO-56
equations 9, 20-25 and 52, evaluated one cell and day at a time with `math`.
"""

import math
from typing import ClassVar

import numpy as np
import pandas as pd
import pytest
import xarray as xr
from seam import SeamContract, driver_seam

from viresco.models.hargreaves import reference_evapotranspiration

MODULE = "viresco.models.hargreaves"
OUTPUTS = ("reference_evapotranspiration",)

DATES = pd.date_range("2021-01-01", periods=365, freq="D")
PIXELS = np.arange(3)
LATITUDE = np.array([51.5, -33.0, 10.0])


def _daily(value: float, units: str, date: str) -> xr.DataArray:
    """One day at two identical pixels, laid out `(pixel, time)`, time not first."""
    return xr.DataArray(
        np.full((2, 1), value),
        dims=["pixel", "time"],
        coords={"pixel": [0, 1], "time": pd.to_datetime([date])},
        attrs={"units": units},
    )


def _static(value: float, units: str) -> xr.DataArray:
    return xr.DataArray(
        np.full(2, value),
        dims=["pixel"],
        coords={"pixel": [0, 1]},
        attrs={"units": units},
    )


def test_hand_calculation_at_example_8():
    """20 degrees south on 3 September, where FAO-56 Example 8 gives Ra = 32.2.

    By hand: 0.0023 * (22.5 + 17.8) * 15**0.5 * 0.408 * 32.2 = 4.716 mm d-1.
    The tolerance allows for Ra being printed to one decimal.
    """
    date = "2015-09-03"
    et0 = reference_evapotranspiration(
        max_temperature=_daily(30.0, "degC", date),
        min_temperature=_daily(15.0, "degC", date),
        latitude=_static(-20.0, "degrees"),
    )
    assert et0.dims == ("time", "pixel")
    assert et0.attrs["units"] == "mm d-1"
    np.testing.assert_allclose(et0, 4.716, rtol=2e-3)


def test_very_cold_day_is_zero():
    date = "2015-01-15"
    et0 = reference_evapotranspiration(
        max_temperature=_daily(-20.0, "degC", date),
        min_temperature=_daily(-30.0, "degC", date),
        latitude=_static(45.0, "degrees"),
    )
    assert (et0 == 0).all()


def test_minimum_above_maximum_is_zero():
    date = "2015-07-06"
    et0 = reference_evapotranspiration(
        max_temperature=_daily(10.0, "degC", date),
        min_temperature=_daily(12.0, "degC", date),
        latitude=_static(45.0, "degrees"),
    )
    assert (et0 == 0).all()


def _reference_cell(t_max: float, t_min: float, latitude: float, day: int) -> float:
    """FAO-56 equations 9, 20-25 and 52, for one cell and day."""
    phi = math.radians(latitude)
    dr = 1 + 0.033 * math.cos(2 * math.pi * day / 365)
    delta = 0.409 * math.sin(2 * math.pi * day / 365 - 1.39)
    ws = math.acos(-math.tan(phi) * math.tan(delta))
    ra = (
        24
        * 60
        / math.pi
        * 0.0820
        * dr
        * (
            ws * math.sin(phi) * math.sin(delta)
            + math.cos(phi) * math.cos(delta) * math.sin(ws)
        )
    )
    et0 = 0.0023 * ((t_max + t_min) / 2 + 17.8) * math.sqrt(t_max - t_min) * ra / 2.45
    return max(et0, 0.0)


@pytest.fixture(scope="module")
def hargreaves_inputs() -> dict[str, xr.DataArray]:
    rng = np.random.default_rng(0)
    season = np.cos(2 * np.pi * (np.asarray(DATES.dayofyear) - 200) / 365)[:, None]
    hemisphere = np.sign(LATITUDE)[None, :]
    t_min = 5.0 + 8.0 * season * hemisphere + rng.normal(0, 2, (len(DATES), 3))
    t_max = t_min + 4.0 + 8.0 * rng.random((len(DATES), 3))

    def temporal(values: np.ndarray) -> xr.DataArray:
        return xr.DataArray(
            values,
            dims=["time", "pixel"],
            coords={"time": DATES, "pixel": PIXELS},
            attrs={"units": "degC"},
        )

    return {
        "max_temperature": temporal(t_max),
        "min_temperature": temporal(t_min),
        "latitude": xr.DataArray(
            LATITUDE,
            dims=["pixel"],
            coords={"pixel": PIXELS},
            attrs={"units": "degrees"},
        ),
    }


class TestHargreavesSeam(SeamContract):
    seam = staticmethod(driver_seam(MODULE, OUTPUTS))
    outputs = OUTPUTS
    dates = DATES
    differs = "reference_evapotranspiration"
    module = MODULE
    node_config: ClassVar = {}
    cached_output = "reference_evapotranspiration"

    @pytest.fixture(scope="class")
    def seam_inputs(self, hargreaves_inputs):
        return hargreaves_inputs

    @pytest.fixture(scope="class")
    def reference(self, hargreaves_inputs):
        t_max = hargreaves_inputs["max_temperature"].values
        t_min = hargreaves_inputs["min_temperature"].values
        days = np.asarray(DATES.dayofyear)
        return {
            "reference_evapotranspiration": np.array(
                [
                    [
                        _reference_cell(t_max[i, j], t_min[i, j], LATITUDE[j], days[i])
                        for j in range(len(PIXELS))
                    ]
                    for i in range(len(DATES))
                ]
            )
        }

    @pytest.fixture
    def node_inputs(self, hargreaves_inputs):
        return hargreaves_inputs
