"""`viresco.models.penman_monteith` against FAO-56's worked examples.

Example numbers are from Allen et al. (1998), FAO Irrigation and Drainage
Paper 56, chapter 3 and annex 2, as printed there.
"""

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from viresco.models.penman_monteith import (
    _extraterrestrial_radiation,
    net_radiation,
    reference_evapotranspiration,
    wind_speed__constant,
)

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
    ra = _extraterrestrial_radiation(xr.DataArray(-20.0), time)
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
        return net_radiation(**inputs)

    def test_net_radiation(self, rn):
        assert rn.dims == ("time", "pixel")
        assert rn.attrs["units"] == "W m-2"
        np.testing.assert_allclose(rn * MJ_PER_DAY_PER_W, 13.28, atol=0.01)

    def test_reference_evapotranspiration(self, inputs, rn):
        et0 = reference_evapotranspiration(
            net_radiation=rn,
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
        net_radiation(shortwave_radiation=_daily(sw, "W m-2", "2015-07-06"), **common)
        for sw in (400.0, 500.0)
    )
    np.testing.assert_allclose(higher - high, 0.77 * 100.0)


def test_negative_reference_evapotranspiration_is_zero():
    date = "2015-12-21"
    et0 = reference_evapotranspiration(
        net_radiation=_daily(-40.0, "W m-2", date),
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
