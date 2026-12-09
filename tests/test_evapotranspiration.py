"""Tests for the crop evapotranspiration nodes (`viresco.models.evapotranspiration`).

The default variant is the grass-reference assumption, K_c = 1, so crop
evapotranspiration is reference evapotranspiration unchanged.
"""

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from viresco.models.evapotranspiration import (
    crop_coefficient__reference,
    crop_evapotranspiration,
)

DATES = pd.date_range("2021-01-01", periods=5, freq="D")


@pytest.fixture
def reference() -> xr.DataArray:
    """Reference evapotranspiration on `(pixel, time)`, time not first."""
    return xr.DataArray(
        np.arange(10.0).reshape(2, 5),
        dims=["pixel", "time"],
        coords={"pixel": [0, 1], "time": DATES},
        attrs={"units": "mm d-1"},
    )


def test_reference_crop_coefficient_is_one(reference):
    k_c = crop_coefficient__reference(reference)
    assert k_c.dims == ("time", "pixel")
    assert k_c.attrs["units"] == "1"
    assert (k_c == 1).all()


def test_crop_evapotranspiration_is_reference_under_the_default(reference):
    et_c = crop_evapotranspiration(reference, crop_coefficient__reference(reference))
    assert et_c.dims == ("time", "pixel")
    assert et_c.attrs["units"] == "mm d-1"
    xr.testing.assert_allclose(et_c, reference.transpose("time", "pixel"))


def test_crop_evapotranspiration_scales_by_the_coefficient(reference):
    k_c = xr.full_like(reference, 0.5).assign_attrs(units="1")
    et_c = crop_evapotranspiration(reference, k_c)
    np.testing.assert_allclose(et_c, 0.5 * reference.transpose("time", "pixel"))


def test_unknown_crop_coefficient_variant_raises(reference):
    with pytest.raises(ValueError, match="crop_coefficient_from"):
        crop_coefficient__reference(reference, crop_coefficient_from="lia")
