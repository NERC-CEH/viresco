"""Tests for interception (`viresco.models.interception`).

The default variant is the no-interception assumption: all precipitation reaches
the soil and all of the crop's demand is left for it.
"""

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from viresco.models.interception import interception__none

DATES = pd.date_range("2021-01-01", periods=5, freq="D")


def _daily(values: np.ndarray) -> xr.DataArray:
    return xr.DataArray(
        values,
        dims=["pixel", "time"],
        coords={"pixel": [0, 1], "time": DATES},
        attrs={"units": "mm d-1"},
    )


@pytest.fixture
def result() -> dict[str, xr.DataArray]:
    rain = _daily(np.arange(10.0).reshape(2, 5))
    demand = _daily(np.linspace(0.5, 4.0, 10).reshape(2, 5))
    return {"precipitation": rain, "demand": demand, **interception__none(rain, demand)}


def test_throughfall_is_precipitation(result):
    xr.testing.assert_allclose(
        result["throughfall"], result["precipitation"].transpose("time", "pixel")
    )


def test_no_water_is_intercepted(result):
    assert (result["interception_evaporation"] == 0).all()


def test_the_soil_gets_all_the_demand(result):
    xr.testing.assert_allclose(
        result["residual_evaporative_demand"],
        result["demand"].transpose("time", "pixel"),
    )


@pytest.mark.parametrize(
    "name", ["throughfall", "interception_evaporation", "residual_evaporative_demand"]
)
def test_outputs_are_time_first_daily_rates(result, name):
    assert result[name].dims == ("time", "pixel")
    assert result[name].attrs["units"] == "mm d-1"


def test_unknown_interception_variant_raises(result):
    with pytest.raises(ValueError, match="interception_from"):
        interception__none(
            result["precipitation"], result["demand"], interception_from="lia"
        )
