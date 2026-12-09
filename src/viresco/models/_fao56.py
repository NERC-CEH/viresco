"""FAO-56 (Allen et al. 1998) equations and coefficients shared by the ET0 models.

Private: no function here is a node. The reference evapotranspiration models
need FAO-56's mean temperature and extraterrestrial radiation, and must agree
on them, since either can feed the same consumers.
"""

from typing import Annotated

import numpy as np
import xarray as xr
from xarray import DataArray
from xarray_annotated import Unit, check_annotations, stamp_output_units

LATENT_HEAT = 2.45
"""Latent heat of vaporisation, MJ kg-1, at about 20 degC (FAO-56 equation 8)."""

MM_PER_MJ = 1 / LATENT_HEAT
"""Evaporation, mm, that 1 MJ m-2 supplies; FAO-56 equation 20 rounds it to 0.408."""

SOLAR_CONSTANT = 0.0820
"""MJ m-2 min-1 (FAO-56 equation 21)."""


@check_annotations
@stamp_output_units(overwrite=True)
def mean_temperature(
    max_temperature: Annotated[DataArray, Unit("degC")],
    min_temperature: Annotated[DataArray, Unit("degC")],
) -> Annotated[DataArray, Unit("degC")]:
    """FAO-56 equation 9: the mean of the daily extremes."""
    return (max_temperature + min_temperature) / 2


@check_annotations
@stamp_output_units(overwrite=True)
def extraterrestrial_radiation(
    latitude: Annotated[DataArray, Unit("degrees")], time: DataArray
) -> Annotated[DataArray, Unit("MJ m-2 d-1")]:
    """FAO-56 equations 21-25: daily radiation at the top of the atmosphere.

    NaN where the sun neither rises nor sets (polar day or night), where the
    sunset hour angle is undefined.
    """
    # Equations 23 and 24: amplitude of the inverse relative Earth-Sun
    # distance, and the solar declination's amplitude (the obliquity) and
    # phase, both in radians.
    eccentricity = 0.033
    max_declination, declination_phase = 0.409, 1.39
    minutes_per_day = 24 * 60

    J = time.dt.dayofyear
    phi = xr.ufuncs.deg2rad(latitude)
    d_r = 1 + eccentricity * xr.ufuncs.cos(2 * np.pi * J / 365)
    delta = max_declination * xr.ufuncs.sin(2 * np.pi * J / 365 - declination_phase)
    omega_s = xr.ufuncs.arccos(-xr.ufuncs.tan(phi) * xr.ufuncs.tan(delta))
    return (
        minutes_per_day
        / np.pi
        * SOLAR_CONSTANT
        * d_r
        * (
            omega_s * xr.ufuncs.sin(phi) * xr.ufuncs.sin(delta)
            + xr.ufuncs.cos(phi) * xr.ufuncs.cos(delta) * xr.ufuncs.sin(omega_s)
        )
    )
