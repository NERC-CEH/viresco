"""Reference evapotranspiration by FAO-56 Penman-Monteith.

FAO-56 (Allen et al. 1998) defines reference evapotranspiration ET0 as the
evapotranspiration of a hypothetical, well-watered grass surface, 0.12 m tall,
with a surface resistance of 70 s m-1 and an albedo of 0.23, and gives the
Penman-Monteith equation for it (its equation 6). This module computes ET0,
`reference_evapotranspiration`, from daily weather: maximum and minimum
temperature, vapour pressure deficit, pressure, wind speed at 2 m, and net
radiation over the reference surface, `net_radiation`, which is a node of its
own estimated from shortwave radiation.

Other estimates of ET0 (Hargreaves, from temperature alone) are alternatives to
this module, producing the same name; catena will not load two.

The config key `wind_speed_from` chooses where wind speed comes from.
`"constant"`, the default, is FAO-56's 2 m s-1 for where no wind data exist
(its section on missing data): an assumption, stated as a node
(`docs/adr/0004-assumptions-are-variants.md`). `"data"` turns that node off, so
`wind_speed` is read as an input.

Soil heat flux is taken as zero, as FAO-56 does for daily steps.
"""

from typing import Annotated

import numpy as np
import xarray as xr
from catena.io import sole_time_dim
from hamilton.function_modifiers import config
from xarray import DataArray
from xarray_annotated import Unit, check_annotations, stamp_output_units

from ..temporal import DAILY

DOMAIN = "water"
"""The process this model represents; see `viresco.registry.DOMAINS`."""

_OTHER_WIND_SPEEDS = ["data"]
"""The non-default `wind_speed_from` values."""

_MJ_PER_DAY_PER_W = 0.0864
"""A mean flux of 1 W m-2 over a day is 0.0864 MJ m-2 d-1."""

_KPA_PER_PA = 1e-3

_SOLAR_CONSTANT = 0.0820
"""MJ m-2 min-1 (FAO-56 equation 21)."""

_STEFAN_BOLTZMANN = 4.903e-9
"""MJ K-4 m-2 d-1 (FAO-56 equation 39)."""

_ALBEDO = 0.23
"""Of the grass reference surface, by FAO-56's definition of ET0."""

_KELVIN = 273.16
"""FAO-56 converts to kelvin with 273.16 in equation 39."""


def _saturation_vapour_pressure(temperature: DataArray) -> DataArray:
    """FAO-56 equation 11, in kPa, from temperature in degrees Celsius."""
    return 0.6108 * xr.ufuncs.exp(17.27 * temperature / (temperature + 237.3))


def _mean_temperature(
    max_temperature: DataArray, min_temperature: DataArray
) -> DataArray:
    """FAO-56 equation 9: the mean of the daily extremes."""
    return (max_temperature + min_temperature) / 2


def _actual_vapour_pressure(
    max_temperature: DataArray, min_temperature: DataArray, vpd: DataArray
) -> DataArray:
    """Actual vapour pressure, kPa, recovered from a deficit at mean temperature.

    Daily VPD, as datasets and `viresco.drivers.humidity` give it, is saturation
    at the daily mean temperature less the actual vapour pressure.
    """
    mean = _mean_temperature(max_temperature, min_temperature)
    actual = _saturation_vapour_pressure(mean) - vpd * _KPA_PER_PA
    return actual.clip(min=0.0)


def _extraterrestrial_radiation(latitude: DataArray, time: DataArray) -> DataArray:
    """FAO-56 equations 21-25, MJ m-2 d-1, from latitude in degrees.

    NaN where the sun neither rises nor sets (polar day or night), where the
    sunset hour angle is undefined.
    """
    day = time.dt.dayofyear
    phi = xr.ufuncs.deg2rad(latitude)
    inverse_distance = 1 + 0.033 * xr.ufuncs.cos(2 * np.pi * day / 365)
    declination = 0.409 * xr.ufuncs.sin(2 * np.pi * day / 365 - 1.39)
    sunset = xr.ufuncs.arccos(-xr.ufuncs.tan(phi) * xr.ufuncs.tan(declination))
    return (
        24
        * 60
        / np.pi
        * _SOLAR_CONSTANT
        * inverse_distance
        * (
            sunset * xr.ufuncs.sin(phi) * xr.ufuncs.sin(declination)
            + xr.ufuncs.cos(phi) * xr.ufuncs.cos(declination) * xr.ufuncs.sin(sunset)
        )
    )


@check_annotations
@stamp_output_units(overwrite=True)
def net_radiation(
    shortwave_radiation: Annotated[DataArray, Unit("W m-2"), DAILY],
    max_temperature: Annotated[DataArray, Unit("degC"), DAILY],
    min_temperature: Annotated[DataArray, Unit("degC"), DAILY],
    vpd: Annotated[DataArray, Unit("Pa"), DAILY],
    latitude: Annotated[DataArray, Unit("degrees")],
    elevation: Annotated[DataArray, Unit("m")],
) -> Annotated[DataArray, Unit("W m-2"), DAILY]:
    """Net radiation over the grass reference surface, as a mean over the day.

    FAO-56 equations 37-40: net shortwave at the reference albedo of 0.23, less
    net longwave from the extreme temperatures, the actual vapour pressure and
    the cloudiness implied by the ratio of shortwave to its clear-sky value. The
    ratio is capped at 1, as FAO-56 requires. The surface is the reference's,
    not the site's: measured net radiation over forest or heather is larger.

    Parameters
    ----------
    shortwave_radiation
        Daily mean downwelling shortwave radiation at the surface (watts per
        square metre).
    max_temperature
        Daily maximum air temperature (degrees Celsius).
    min_temperature
        Daily minimum air temperature (degrees Celsius).
    vpd
        Daily vapour pressure deficit at the daily mean temperature (pascals).
    latitude
        Latitude of each cell (degrees north). Beyond the polar circles the
        clear-sky radiation is undefined on days of polar day or night, and the
        result there is NaN.
    elevation
        Elevation above sea level (metres), for the clear-sky radiation.
    """
    time = sole_time_dim(shortwave_radiation, "shortwave_radiation")
    shortwave = shortwave_radiation * _MJ_PER_DAY_PER_W
    clear_sky = (0.75 + 2e-5 * elevation) * _extraterrestrial_radiation(
        latitude, shortwave_radiation[time]
    )
    relative_shortwave = (shortwave / clear_sky).clip(max=1.0)
    actual = _actual_vapour_pressure(max_temperature, min_temperature, vpd)
    emission = (
        _STEFAN_BOLTZMANN
        * ((max_temperature + _KELVIN) ** 4 + (min_temperature + _KELVIN) ** 4)
        / 2
    )
    longwave = (
        emission
        * (0.34 - 0.14 * xr.ufuncs.sqrt(actual))
        * (1.35 * relative_shortwave - 0.35)
    )
    net = (1 - _ALBEDO) * shortwave - longwave
    return (net / _MJ_PER_DAY_PER_W).transpose(time, ...)


@config.when_not_in(wind_speed_from=_OTHER_WIND_SPEEDS)
@check_annotations
@stamp_output_units(overwrite=True)
def wind_speed__constant(
    max_temperature: Annotated[DataArray, Unit("degC"), DAILY],
    *,
    wind_speed_from: str = "constant",
    constant_wind_speed: float = 2.0,
) -> Annotated[DataArray, Unit("m s-1"), DAILY]:
    """Constant wind speed at 2 m, for a pipeline with no wind data.

    This is an assumption, not a measurement. FAO-56 recommends 2 m s-1, the
    average over 2000 weather stations, as a temporary measure where no wind
    data exist.

    Parameters
    ----------
    max_temperature
        Daily maximum air temperature (degrees Celsius); read for its grid and
        calendar only.

    Other Parameters
    ----------------
    wind_speed_from
        Where wind speed comes from. `"constant"` is this node; `"data"` turns
        it off, so `wind_speed` is read as an input. Written into generated
        configs so the assumption is visible there.
    constant_wind_speed
        The wind speed at 2 m (metres per second).

    Raises
    ------
    ValueError
        If `wind_speed_from` names a variant that does not exist.
    """
    if wind_speed_from != "constant":
        raise ValueError(
            f"wind_speed_from = {wind_speed_from!r} is not a variant; "
            f"the variants are 'constant' and 'data'"
        )
    time = sole_time_dim(max_temperature, "max_temperature")
    return xr.full_like(max_temperature, constant_wind_speed).transpose(time, ...)


@check_annotations
@stamp_output_units(overwrite=True)
def reference_evapotranspiration(
    net_radiation: Annotated[DataArray, Unit("W m-2"), DAILY],
    max_temperature: Annotated[DataArray, Unit("degC"), DAILY],
    min_temperature: Annotated[DataArray, Unit("degC"), DAILY],
    vpd: Annotated[DataArray, Unit("Pa"), DAILY],
    pressure: Annotated[DataArray, Unit("Pa"), DAILY],
    wind_speed: Annotated[DataArray, Unit("m s-1"), DAILY],
) -> Annotated[DataArray, Unit("mm d-1"), DAILY]:
    """FAO-56 Penman-Monteith reference evapotranspiration, ET0.

    FAO-56 equation 6, with soil heat flux zero. The saturation vapour pressure
    is the mean of its values at the daily extremes (equation 12), and the
    actual vapour pressure is recovered from `vpd` at the mean temperature, so
    the deficit used is larger than `vpd` by the convexity of saturation in
    temperature, as FAO-56 intends. A negative daily value, possible on a
    still, humid winter day, is set to zero.

    Parameters
    ----------
    net_radiation
        Daily mean net radiation over the reference surface (watts per square
        metre).
    max_temperature
        Daily maximum air temperature (degrees Celsius).
    min_temperature
        Daily minimum air temperature (degrees Celsius).
    vpd
        Daily vapour pressure deficit at the daily mean temperature (pascals),
        as `viresco.drivers.humidity` derives it. That driver uses pyrealm's
        saturation vapour pressure, this node FAO-56's equation 11.
    pressure
        Daily mean atmospheric pressure (pascals).
    wind_speed
        Daily mean wind speed at 2 m above the surface (metres per second).
        Convert a 10 m wind, as ERA5 gives, with FAO-56 equation 47 where the
        data enter: u2 = 0.748 u10.
    """
    time = sole_time_dim(net_radiation, "net_radiation")
    mean = _mean_temperature(max_temperature, min_temperature)
    saturation = (
        _saturation_vapour_pressure(max_temperature)
        + _saturation_vapour_pressure(min_temperature)
    ) / 2
    deficit = saturation - _actual_vapour_pressure(
        max_temperature, min_temperature, vpd
    )
    slope = 4098 * _saturation_vapour_pressure(mean) / (mean + 237.3) ** 2
    psychrometric = 0.665e-3 * pressure * _KPA_PER_PA
    radiative = 0.408 * slope * net_radiation * _MJ_PER_DAY_PER_W
    aerodynamic = psychrometric * 900 / (mean + 273) * wind_speed * deficit
    et0 = (radiative + aerodynamic) / (slope + psychrometric * (1 + 0.34 * wind_speed))
    return et0.clip(min=0.0).transpose(time, ...)
