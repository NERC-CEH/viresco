"""`viresco.models.penman_monteith` against FAO-56's worked examples.

Example numbers are from Allen et al. (1998), FAO Irrigation and Drainage
Paper 56, chapter 3 and annex 2, as printed there.
"""

import math
from typing import ClassVar

import numpy as np
import pandas as pd
import pytest
import xarray as xr
from seam import SeamContract, driver_seam

from viresco.models._fao56 import extraterrestrial_radiation
from viresco.models.penman_monteith import (
    reference_evapotranspiration,
    reference_net_radiation,
    wind_speed__constant,
)

MODULE = "viresco.models.penman_monteith"
MJ_PER_DAY_PER_W = 0.0864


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


def _saturation(temperature: float) -> float:
    """FAO-56 equation 11 (kPa)."""
    return 0.6108 * np.exp(17.27 * temperature / (temperature + 237.3))


def test_extraterrestrial_radiation_matches_example_8():
    """Example 8: 20 degrees south on 3 September, Ra = 32.2 MJ m-2 d-1."""
    time = xr.DataArray(pd.to_datetime(["2015-09-03"]), dims=["time"])
    ra = extraterrestrial_radiation(
        xr.DataArray(-20.0, attrs={"units": "degrees"}), time
    )
    np.testing.assert_allclose(ra, 32.2, atol=0.05)


class TestExample18:
    """Example 18: Brussels (50 deg 48' N, 100 m) on 6 July.

    FAO-56 gives the actual vapour pressure, 1.409 kPa, rather than a deficit;
    the `vpd` input is the deficit that gives it at the mean temperature.
    """

    DATE = "2015-07-06"
    T_MAX, T_MIN = 21.5, 12.3
    ACTUAL = 1.409
    SHORTWAVE = 22.07  # MJ m-2 d-1
    WIND = 2.078  # m s-1 at 2 m, from 10 km h-1 at 10 m
    PRESSURE = 100.1  # kPa

    @pytest.fixture
    def inputs(self) -> dict[str, xr.DataArray]:
        mean = (self.T_MAX + self.T_MIN) / 2
        vpd = (_saturation(mean) - self.ACTUAL) * 1000
        return {
            "shortwave_radiation": _daily(
                self.SHORTWAVE / MJ_PER_DAY_PER_W, "W m-2", self.DATE
            ),
            "max_temperature": _daily(self.T_MAX, "degC", self.DATE),
            "min_temperature": _daily(self.T_MIN, "degC", self.DATE),
            "vpd": _daily(vpd, "Pa", self.DATE),
            "latitude": _static(50.8, "degrees"),
            "elevation": _static(100.0, "m"),
        }

    @pytest.fixture
    def rn(self, inputs) -> xr.DataArray:
        return reference_net_radiation(**inputs)

    def test_reference_net_radiation(self, rn):
        assert rn.dims == ("time", "pixel")
        assert rn.attrs["units"] == "W m-2"
        np.testing.assert_allclose(rn * MJ_PER_DAY_PER_W, 13.28, atol=0.01)

    def test_reference_evapotranspiration(self, inputs, rn):
        et0 = reference_evapotranspiration(
            reference_net_radiation=rn,
            max_temperature=inputs["max_temperature"],
            min_temperature=inputs["min_temperature"],
            vpd=inputs["vpd"],
            pressure=_daily(self.PRESSURE * 1000, "Pa", self.DATE),
            wind_speed=_daily(self.WIND, "m s-1", self.DATE),
        )
        assert et0.dims == ("time", "pixel")
        assert et0.attrs["units"] == "mm d-1"
        np.testing.assert_allclose(et0, 3.9, atol=0.05)


def test_shortwave_above_clear_sky_is_capped():
    """Rs / Rso is capped at 1, so more shortwave changes only the net shortwave."""
    common = {
        "max_temperature": _daily(20.0, "degC", "2015-07-06"),
        "min_temperature": _daily(10.0, "degC", "2015-07-06"),
        "vpd": _daily(500.0, "Pa", "2015-07-06"),
        "latitude": _static(50.0, "degrees"),
        "elevation": _static(0.0, "m"),
    }
    high, higher = (
        reference_net_radiation(
            shortwave_radiation=_daily(sw, "W m-2", "2015-07-06"), **common
        )
        for sw in (400.0, 500.0)
    )
    np.testing.assert_allclose(higher - high, 0.77 * 100.0)


def test_negative_reference_evapotranspiration_is_zero():
    date = "2015-12-21"
    et0 = reference_evapotranspiration(
        reference_net_radiation=_daily(-40.0, "W m-2", date),
        max_temperature=_daily(2.0, "degC", date),
        min_temperature=_daily(0.0, "degC", date),
        vpd=_daily(0.0, "Pa", date),
        pressure=_daily(101325.0, "Pa", date),
        wind_speed=_daily(0.5, "m s-1", date),
    )
    assert (et0 == 0).all()


def test_constant_wind_speed():
    wind = wind_speed__constant(_daily(20.0, "degC", "2015-07-06"))
    assert wind.dims == ("time", "pixel")
    assert wind.attrs["units"] == "m s-1"
    assert (wind == 2.0).all()


def test_unknown_wind_speed_variant_raises():
    with pytest.raises(ValueError, match="wind_speed_from"):
        wind_speed__constant(_daily(20.0, "degC", "2015-07-06"), wind_speed_from="dta")


SEAM_DATES = pd.date_range("2021-01-01", periods=365, freq="D")
SEAM_PIXELS = np.arange(3)
SEAM_LATITUDE = np.array([51.5, -33.0, 10.0])
SEAM_ELEVATION = np.array([100.0, 600.0, 0.0])
SEAM_OUTPUTS = ("reference_net_radiation", "reference_evapotranspiration")


def _reference_cell(
    sw: float,
    t_max: float,
    t_min: float,
    vpd: float,
    p: float,
    lat: float,
    z: float,
    day: int,
) -> tuple[float, float]:
    """FAO-56 equations 6-13 and 21-40 for one cell and day, with `math`.

    Wind is the default constant, 2 m s-1. Returns net radiation (W m-2) and
    ET0 (mm d-1).
    """

    def e0(t: float) -> float:
        return 0.6108 * math.exp(17.27 * t / (t + 237.3))

    t = (t_max + t_min) / 2
    e_a = max(e0(t) - vpd / 1000, 0.0)
    phi = math.radians(lat)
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
    rs = sw * 0.0864
    ratio = min(rs / ((0.75 + 2e-5 * z) * ra), 1.0)
    rnl = (
        4.903e-9
        * ((t_max + 273.15) ** 4 + (t_min + 273.15) ** 4)
        / 2
        * (0.34 - 0.14 * math.sqrt(e_a))
        * (1.35 * ratio - 0.35)
    )
    rn = 0.77 * rs - rnl
    slope = 17.27 * 237.3 * e0(t) / (t + 237.3) ** 2
    gamma = 1.013e-3 * (p / 1000) / (0.622 * 2.45)
    u2 = 2.0
    deficit = (e0(t_max) + e0(t_min)) / 2 - e_a
    et0 = (slope * rn / 2.45 + gamma * 900 / (t + 273.15) * u2 * deficit) / (
        slope + gamma * (1 + 0.34 * u2)
    )
    return rn / 0.0864, max(et0, 0.0)


@pytest.fixture(scope="module")
def penman_monteith_inputs() -> dict[str, xr.DataArray]:
    rng = np.random.default_rng(0)
    n = (len(SEAM_DATES), len(SEAM_PIXELS))
    season = np.cos(2 * np.pi * (np.asarray(SEAM_DATES.dayofyear) - 200) / 365)
    summer = season[:, None] * np.sign(SEAM_LATITUDE)[None, :]
    t_min = 5.0 + 8.0 * summer + rng.normal(0, 2, n)
    t_max = t_min + 4.0 + 8.0 * rng.random(n)

    def temporal(values: np.ndarray, units: str) -> xr.DataArray:
        return xr.DataArray(
            values,
            dims=["time", "pixel"],
            coords={"time": SEAM_DATES, "pixel": SEAM_PIXELS},
            attrs={"units": units},
        )

    def static(values: np.ndarray, units: str) -> xr.DataArray:
        return xr.DataArray(
            values,
            dims=["pixel"],
            coords={"pixel": SEAM_PIXELS},
            attrs={"units": units},
        )

    return {
        "shortwave_radiation": temporal(
            130 + 90 * summer + rng.normal(0, 20, n), "W m-2"
        ),
        "max_temperature": temporal(t_max, "degC"),
        "min_temperature": temporal(t_min, "degC"),
        "vpd": temporal(200 + 600 * rng.random(n), "Pa"),
        "pressure": temporal(
            101325 - 11 * SEAM_ELEVATION + rng.normal(0, 300, n), "Pa"
        ),
        "latitude": static(SEAM_LATITUDE, "degrees"),
        "elevation": static(SEAM_ELEVATION, "m"),
    }


class TestPenmanMonteithSeam(SeamContract):
    """The module's nodes, composed by catena, against a scalar transcription."""

    seam = staticmethod(driver_seam(MODULE, SEAM_OUTPUTS))
    outputs = SEAM_OUTPUTS
    dates = SEAM_DATES
    differs = "reference_evapotranspiration"
    module = MODULE
    node_config: ClassVar = {}
    cached_output = "reference_evapotranspiration"

    @pytest.fixture(scope="class")
    def seam_inputs(self, penman_monteith_inputs):
        return penman_monteith_inputs

    @pytest.fixture(scope="class")
    def reference(self, penman_monteith_inputs):
        v = {k: a.values for k, a in penman_monteith_inputs.items()}
        days = np.asarray(SEAM_DATES.dayofyear)
        cells = np.array(
            [
                [
                    _reference_cell(
                        v["shortwave_radiation"][i, j],
                        v["max_temperature"][i, j],
                        v["min_temperature"][i, j],
                        v["vpd"][i, j],
                        v["pressure"][i, j],
                        SEAM_LATITUDE[j],
                        SEAM_ELEVATION[j],
                        days[i],
                    )
                    for j in range(len(SEAM_PIXELS))
                ]
                for i in range(len(SEAM_DATES))
            ]
        )
        return {name: cells[..., k] for k, name in enumerate(SEAM_OUTPUTS)}

    @pytest.fixture
    def node_inputs(self, penman_monteith_inputs):
        return penman_monteith_inputs
