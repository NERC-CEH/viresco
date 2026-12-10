"""`viresco.models.pedotransfer`, and the bucket sized by it.

Cosby et al. (1984) print no worked example, so the regressions are checked
against a hand calculation from their Table 4, with `math`; the retention curve
is checked by its ordering across the texture triangle.
"""

import math

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from viresco.models.bucket import bucket_field_capacity_fraction__pedotransfer
from viresco.models.pedotransfer import (
    field_capacity,
    max_soil_moisture__pedotransfer,
    pedotransfer__cosby,
    rooting_depth__constant,
    wilting_point,
)

SAND, CLAY = 40.0, 25.0
"""A loam, near the middle of the texture triangle."""


def _percent(values) -> xr.DataArray:
    return xr.DataArray(
        np.atleast_1d(np.asarray(values, dtype=float)),
        dims=["cell"],
        attrs={"units": "percent"},
    )


def _curve(sand, clay) -> tuple[xr.DataArray, ...]:
    h = pedotransfer__cosby(_percent(sand), _percent(clay))
    params = (
        h["saturated_water_content"],
        h["brooks_corey_b"],
        h["saturated_matric_potential"],
    )
    return (*params, field_capacity(*params), wilting_point(*params))


def _by_hand(sand: float, clay: float) -> dict[str, float]:
    """Cosby et al. (1984) Table 4 and the Campbell curve, for one soil."""
    silt = 100 - sand - clay
    b = 3.10 + 0.157 * clay - 0.003 * sand
    psi_s = -(10 ** (1.54 - 0.0095 * sand + 0.0063 * silt)) / 100  # cm to m
    theta_s = (50.5 - 0.142 * sand - 0.037 * clay) / 100
    k_s = 10 ** (-0.60 + 0.0126 * sand - 0.0064 * clay) * 25.4 * 24  # in/h to mm/d

    def theta(kpa: float) -> float:
        head = kpa * 1000 / (1000 * 9.80665)
        return theta_s * (head / psi_s) ** (-1 / b)

    return {
        "brooks_corey_b": b,
        "saturated_matric_potential": psi_s,
        "saturated_water_content": theta_s,
        "saturated_hydraulic_conductivity": k_s,
        "field_capacity": theta(-33.0),
        "wilting_point": theta(-1500.0),
    }


def test_cosby_matches_a_hand_calculation():
    expected = _by_hand(SAND, CLAY)
    h = pedotransfer__cosby(_percent(SAND), _percent(CLAY))
    for name, value in h.items():
        np.testing.assert_allclose(value, expected[name], rtol=1e-12, err_msg=name)
    *_, fc, wp = _curve(SAND, CLAY)
    np.testing.assert_allclose(fc, expected["field_capacity"], rtol=1e-12)
    np.testing.assert_allclose(wp, expected["wilting_point"], rtol=1e-12)


def test_hand_calculation_is_plausible_for_a_loam():
    """Loam holds roughly 0.3 at field capacity and 0.15 at the wilting point."""
    expected = _by_hand(SAND, CLAY)
    assert 0.25 < expected["field_capacity"] < 0.35
    assert 0.1 < expected["wilting_point"] < 0.2
    assert math.isclose(expected["saturated_water_content"], 0.4390, abs_tol=1e-4)


def test_water_contents_are_ordered_across_the_texture_triangle():
    sand, clay = np.meshgrid(np.arange(0.0, 101.0, 5.0), np.arange(0.0, 101.0, 5.0))
    valid = sand + clay <= 100
    theta_s, b, psi_s, fc, wp = _curve(sand[valid], clay[valid])
    assert (wp > 0).all()
    assert (wp < fc).all()
    assert (fc < theta_s).all()
    assert (theta_s < 1).all()
    assert (b > 0).all()
    assert (psi_s < 0).all()


def test_units_are_stamped():
    theta_s, b, psi_s, fc, wp = _curve(SAND, CLAY)
    assert theta_s.attrs["units"] == "m3 m-3"
    assert b.attrs["units"] == "1"
    assert psi_s.attrs["units"] == "m"
    assert fc.attrs["units"] == wp.attrs["units"] == "m3 m-3"


@pytest.mark.parametrize(("sand", "clay"), [(70.0, 40.0), (-1.0, 20.0), (20.0, 101.0)])
def test_a_texture_that_is_not_one_raises(sand, clay):
    with pytest.raises(ValueError, match="percent"):
        pedotransfer__cosby(_percent(sand), _percent(clay))


def test_missing_texture_gives_nan():
    h = pedotransfer__cosby(_percent([SAND, np.nan]), _percent([CLAY, np.nan]))
    assert np.isfinite(h["brooks_corey_b"][0])
    assert np.isnan(h["brooks_corey_b"][1])


def test_unknown_hydraulics_variant_raises():
    with pytest.raises(ValueError, match="hydraulics_from"):
        pedotransfer__cosby(_percent(SAND), _percent(CLAY), hydraulics_from="cosbey")


def test_a_wetter_field_capacity_potential_holds_more_water():
    theta_s, b, psi_s, fc, _ = _curve(SAND, CLAY)
    wetter = field_capacity(theta_s, b, psi_s, field_capacity_potential=-10.0)
    assert (wetter > fc).all()


def test_a_positive_potential_raises():
    theta_s, b, psi_s, *_ = _curve(SAND, CLAY)
    with pytest.raises(ValueError, match="negative"):
        wilting_point(theta_s, b, psi_s, wilting_point_potential=1500.0)


def test_constant_rooting_depth():
    depth = rooting_depth__constant(_percent([SAND, SAND]))
    assert depth.attrs["units"] == "m"
    assert (depth == 1.0).all()


@pytest.mark.parametrize(
    "settings", [{"rooting_depth_from": "roots"}, {"constant_rooting_depth": 0.0}]
)
def test_constant_rooting_depth_rejects_bad_settings(settings):
    with pytest.raises(ValueError, match="rooting_depth"):
        rooting_depth__constant(_percent(SAND), **settings)


def test_max_soil_moisture_is_plant_available_water_over_the_rooting_depth():
    *_, fc, wp = _curve(SAND, CLAY)
    depth = xr.DataArray([0.5], dims=["cell"], attrs={"units": "m"})
    capacity = max_soil_moisture__pedotransfer(fc, wp, depth)
    assert capacity.attrs["units"] == "mm"
    expected = _by_hand(SAND, CLAY)
    np.testing.assert_allclose(
        capacity,
        (expected["field_capacity"] - expected["wilting_point"]) * 500,
        rtol=1e-12,
    )


def test_bucket_field_capacity_fraction_is_within_the_unit_interval():
    theta_s, _, _, fc, wp = _curve([10.0, SAND, 80.0], [50.0, CLAY, 5.0])
    fraction = bucket_field_capacity_fraction__pedotransfer(fc, wp, theta_s)
    assert fraction.attrs["units"] == "1"
    assert ((fraction > 0) & (fraction < 1)).all()


def test_the_bucket_runs_on_soil_texture_through_catena():
    """Texture to capacity and field-capacity fraction, then the bucket."""
    from catena import build_driver

    rng = np.random.default_rng(0)
    dates = pd.date_range("2021-01-01", periods=2 * 365, freq="D")
    cells = np.arange(3)

    def daily(values: np.ndarray, units: str) -> xr.DataArray:
        return xr.DataArray(
            values,
            dims=["time", "cell"],
            coords={"time": dates, "cell": cells},
            attrs={"units": units},
        )

    def static(values: list[float]) -> xr.DataArray:
        return xr.DataArray(
            values, dims=["cell"], coords={"cell": cells}, attrs={"units": "percent"}
        )

    season = np.cos(2 * np.pi * (dates.day_of_year.to_numpy() - 200) / 365)[:, None]
    inputs = {
        "precipitation": daily(rng.gamma(0.5, 4.0, (len(dates), 3)), "mm d-1"),
        "reference_evapotranspiration": daily(
            np.broadcast_to(2.0 + 1.5 * season, (len(dates), 3)).copy(), "mm d-1"
        ),
        "sand_content": static([15.0, SAND, 75.0]),
        "clay_content": static([45.0, CLAY, 5.0]),
    }
    modules = [
        "viresco.models.crop_coefficient",
        "viresco.models.interception",
        "viresco.models.pedotransfer",
        "viresco.models.bucket",
    ]
    config = {
        "max_soil_moisture_from": "pedotransfer",
        "bucket_field_capacity_from": "pedotransfer",
    }
    out = build_driver(modules, config).execute(
        ["soil_moisture", "max_soil_moisture", "bucket_field_capacity_fraction"],
        inputs=inputs,
    )
    full = out["max_soil_moisture"] / out["bucket_field_capacity_fraction"]
    assert np.isfinite(out["soil_moisture"]).all()
    assert (out["soil_moisture"] >= 0).all()
    assert (out["soil_moisture"] <= full + 1e-9).all()
    assert out["max_soil_moisture"][1] > out["max_soil_moisture"][2], (
        "loam holds more than sand"
    )
