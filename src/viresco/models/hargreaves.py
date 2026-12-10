"""Reference evapotranspiration by the Hargreaves equation.

Hargreaves and Samani (1985) estimate the grass reference evapotranspiration
ET0 from daily maximum and minimum temperature and extraterrestrial radiation
alone: the temperature range stands in for cloudiness, and so for the share of
extraterrestrial radiation reaching the surface. FAO-56 (Allen et al. 1998,
its equation 52) gives it as the alternative to Penman-Monteith where solar
radiation, humidity or wind data are missing, and asks that it be checked
against Penman-Monteith in each new region.

This module computes `reference_evapotranspiration`, the name
`viresco.models.penman_monteith` also produces: the two are alternatives, and
catena will not load both.
"""

from typing import Annotated

from catena.io import sole_time_dim
from xarray import DataArray
from xarray_annotated import Unit, check_annotations, stamp_output_units

from ..temporal import DAILY
from ._fao56 import MM_PER_MJ, extraterrestrial_radiation, mean_temperature

DOMAIN = "water"
"""The process this model represents; see `viresco.registry.DOMAINS`."""


@check_annotations
@stamp_output_units(overwrite=True)
def reference_evapotranspiration(
    max_temperature: Annotated[DataArray, Unit("degC"), DAILY],
    min_temperature: Annotated[DataArray, Unit("degC"), DAILY],
    latitude: Annotated[DataArray, Unit("degrees")],
) -> Annotated[DataArray, Unit("mm d-1"), DAILY]:
    r"""Hargreaves reference evapotranspiration, ET0.

    FAO-56 equation 52,

    $$
    ET_0 = C_H \, (T + T_H) \, (T_{max} - T_{min})^{0.5} \, R_a ,
    $$

    with $T$ the mean of the daily extremes (equation 9) and $R_a$ the
    extraterrestrial radiation (equations 21-25) as equivalent evaporation
    (equation 20). The coefficients $C_H = 0.0023$ and $T_H = 17.8$ degC are
    FAO-56's, uncalibrated. A negative value, below a mean temperature of
    $-T_H$, is set to zero, as is the value on a day whose minimum exceeds its
    maximum.

    Parameters
    ----------
    max_temperature
        Daily maximum air temperature (degrees Celsius).
    min_temperature
        Daily minimum air temperature (degrees Celsius).
    latitude
        Latitude of each cell (degrees north).

    Notes
    -----
    Beyond the polar circles the extraterrestrial radiation is undefined on days
    of polar day or night, and the result there is NaN.

    References
    ----------
    Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998). Crop
    evapotranspiration: guidelines for computing crop water requirements. FAO
    Irrigation and Drainage Paper 56. FAO, Rome.

    Hargreaves, G. H. and Samani, Z. A. (1985). Reference crop
    evapotranspiration from temperature. Applied Engineering in Agriculture
    1(2), 96-99.
    """
    # C_H: Hargreaves and Samani's empirical coefficient (degC-1.5).
    # T_H: the offset (degC) added to the mean temperature.
    C_H, T_H = 0.0023, 17.8

    time = sole_time_dim(max_temperature, "max_temperature")
    # Daily extremes and their mean (degC); a minimum above the maximum gives
    # a range of zero.
    T_max, T_min = max_temperature, min_temperature.clip(max=max_temperature)
    T = mean_temperature(max_temperature, min_temperature)
    # Extraterrestrial radiation as equivalent evaporation (mm d-1).
    R_a = MM_PER_MJ * extraterrestrial_radiation(latitude, max_temperature[time])

    ET_0 = C_H * (T + T_H) * (T_max - T_min) ** 0.5 * R_a
    return ET_0.clip(min=0.0).transpose(time, ...)
