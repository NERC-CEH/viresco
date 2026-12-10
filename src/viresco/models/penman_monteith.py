"""Reference evapotranspiration by FAO-56 Penman-Monteith.

FAO-56 (Allen et al. 1998) defines reference evapotranspiration ET0 as the
evapotranspiration of a hypothetical, well-watered grass surface, 0.12 m tall,
with a surface resistance of 70 s m-1 and an albedo of 0.23, and gives the
Penman-Monteith equation for it (its equation 6). This module computes ET0,
`reference_evapotranspiration`, from daily weather: maximum and minimum
temperature, vapour pressure deficit, pressure, wind speed at 2 m, and net
radiation over the reference surface, `reference_net_radiation`, which is a node
of its own estimated from shortwave radiation.

`viresco.models.hargreaves` estimates ET0 from temperature alone. It is an
alternative to this module, producing the same name; catena will not load two.

The config key `wind_speed_from` chooses where wind speed comes from.
`"constant"`, the default, is FAO-56's 2 m s-1 for where no wind data exist
(its section on missing data): an assumption, stated as a node
(`docs/adr/0004-assumptions-are-variants.md`). `"data"` turns that node off, so
`wind_speed` is read as an input.

Soil heat flux is taken as zero, as FAO-56 does for daily steps.
"""

from typing import Annotated

import xarray as xr
from catena.io import sole_time_dim
from hamilton.function_modifiers import config
from xarray import DataArray
from xarray_annotated import Unit, check_annotations, stamp_output_units

from ..temporal import DAILY
from ._fao56 import LATENT_HEAT, MM_PER_MJ, extraterrestrial_radiation, mean_temperature

DOMAIN = "water"
"""The process this model represents; see `viresco.registry.DOMAINS`."""

_OTHER_WIND_SPEEDS = ["data"]
"""The non-default `wind_speed_from` values."""

_MJ_PER_DAY_PER_W = 86400 / 1e6
"""Daily total, MJ m-2 d-1, of a mean flux of 1 W m-2."""

_ZERO_CELSIUS = 273.15
"""Kelvin. FAO-56 rounds it to 273 in equation 6 and 273.16 in equation 39."""

_REFERENCE_ALBEDO = 0.23
"""Albedo of the grass reference surface, by FAO-56's definition of ET0."""

_STEFAN_BOLTZMANN = 4.903e-9
"""MJ K-4 m-2 d-1 (FAO-56 equation 39)."""

_SATURATION_AT_ZERO = 0.6108
"""Saturation vapour pressure at 0 degC, kPa (FAO-56 equation 11)."""

_MAGNUS_B = 17.27
"""Dimensionless coefficient of FAO-56's Magnus form of saturation (equation 11)."""

_MAGNUS_C = 237.3
"""Coefficient, degC, of the same form. Equation 13 writes B C as 4098."""


@check_annotations
@stamp_output_units(overwrite=True)
def _saturation_vapour_pressure(
    temperature: Annotated[DataArray, Unit("degC")],
) -> Annotated[DataArray, Unit("kPa")]:
    """FAO-56 equation 11."""
    T = temperature
    return _SATURATION_AT_ZERO * xr.ufuncs.exp(_MAGNUS_B * T / (T + _MAGNUS_C))


@check_annotations
@stamp_output_units(overwrite=True)
def _saturation_slope(
    temperature: Annotated[DataArray, Unit("degC")],
) -> Annotated[DataArray, Unit("kPa K-1")]:
    """FAO-56 equation 13: the derivative of equation 11 in temperature."""
    T = temperature
    return _MAGNUS_B * _MAGNUS_C * _saturation_vapour_pressure(T) / (T + _MAGNUS_C) ** 2


@check_annotations
@stamp_output_units(overwrite=True)
def _actual_vapour_pressure(
    max_temperature: Annotated[DataArray, Unit("degC")],
    min_temperature: Annotated[DataArray, Unit("degC")],
    vpd: Annotated[DataArray, Unit("Pa")],
) -> Annotated[DataArray, Unit("kPa")]:
    """Actual vapour pressure, recovered from a deficit at the mean temperature.

    Daily VPD, as datasets and `viresco.drivers.humidity` give it, is saturation
    at the daily mean temperature less the actual vapour pressure.
    """
    T = mean_temperature(max_temperature, min_temperature)
    e_a = _saturation_vapour_pressure(T) - vpd / 1000
    return e_a.clip(min=0.0)


@check_annotations
@stamp_output_units(overwrite=True)
def reference_net_radiation(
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
    ratio is capped at 1, as FAO-56 requires.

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
        Latitude of each cell (degrees north).
    elevation
        Elevation above sea level (metres).

    See Also
    --------
    viresco.drivers.humidity : Derives `vpd` from specific or relative humidity.

    Notes
    -----
    The surface is the reference's, not the site's: measured net radiation over
    forest or heather is larger, and is not a substitute for this node.

    Beyond the polar circles the clear-sky radiation is undefined on days of
    polar day or night, and the result there is NaN.

    References
    ----------
    Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998). Crop
    evapotranspiration: guidelines for computing crop water requirements. FAO
    Irrigation and Drainage Paper 56. FAO, Rome.
    """
    # Equation 37: clear-sky transmissivity at sea level, and its rise with
    # elevation (m-1).
    clear_sky_transmissivity, transmissivity_per_metre = 0.75, 2e-5
    # Equation 39: net emissivity of surface and atmosphere from e_a (kPa), and
    # the cloudiness factor from R_s / R_so.
    emissivity_offset, emissivity_slope = 0.34, 0.14
    cloudiness_slope, cloudiness_offset = 1.35, 0.35

    time = sole_time_dim(shortwave_radiation, "shortwave_radiation")
    R_s = shortwave_radiation * _MJ_PER_DAY_PER_W
    R_a = extraterrestrial_radiation(latitude, shortwave_radiation[time])
    R_so = (clear_sky_transmissivity + transmissivity_per_metre * elevation) * R_a
    e_a = _actual_vapour_pressure(max_temperature, min_temperature, vpd)
    T_max_K = max_temperature + _ZERO_CELSIUS
    T_min_K = min_temperature + _ZERO_CELSIUS

    R_ns = (1 - _REFERENCE_ALBEDO) * R_s
    R_nl = (
        _STEFAN_BOLTZMANN
        * (T_max_K**4 + T_min_K**4)
        / 2
        * (emissivity_offset - emissivity_slope * xr.ufuncs.sqrt(e_a))
        * (cloudiness_slope * (R_s / R_so).clip(max=1.0) - cloudiness_offset)
    )
    R_n = R_ns - R_nl
    return (R_n / _MJ_PER_DAY_PER_W).transpose(time, ...)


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
    reference_net_radiation: Annotated[DataArray, Unit("W m-2"), DAILY],
    max_temperature: Annotated[DataArray, Unit("degC"), DAILY],
    min_temperature: Annotated[DataArray, Unit("degC"), DAILY],
    vpd: Annotated[DataArray, Unit("Pa"), DAILY],
    pressure: Annotated[DataArray, Unit("Pa"), DAILY],
    wind_speed: Annotated[DataArray, Unit("m s-1"), DAILY],
) -> Annotated[DataArray, Unit("mm d-1"), DAILY]:
    """FAO-56 Penman-Monteith reference evapotranspiration, ET0.

    FAO-56 equation 6, with soil heat flux zero. The saturation vapour pressure
    is the mean of its values at the daily extremes (equation 12), and the
    actual vapour pressure is recovered from `vpd` at the mean temperature. A
    negative daily value, possible on a still, humid winter day, is set to zero.

    Parameters
    ----------
    reference_net_radiation
        Daily mean net radiation over the reference surface (watts per square
        metre).
    max_temperature
        Daily maximum air temperature (degrees Celsius).
    min_temperature
        Daily minimum air temperature (degrees Celsius).
    vpd
        Daily vapour pressure deficit at the daily mean temperature (pascals).
    pressure
        Daily mean atmospheric pressure (pascals).
    wind_speed
        Daily mean wind speed at 2 m above the surface (metres per second).

    See Also
    --------
    reference_net_radiation : Estimates the net radiation from shortwave.
    viresco.drivers.humidity : Derives `vpd` from specific or relative humidity.

    Notes
    -----
    The deficit used is larger than `vpd`, by the convexity of saturation in
    temperature, as FAO-56 intends. `viresco.drivers.humidity` computes
    saturation with pyrealm's formula rather than equation 11, so `vpd` from it
    does not recover its actual vapour pressure exactly.

    Convert a 10 m wind, as ERA5 gives, to 2 m where the data enter, with
    FAO-56 equation 47: u2 = 0.748 u10.

    References
    ----------
    Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998). Crop
    evapotranspiration: guidelines for computing crop water requirements. FAO
    Irrigation and Drainage Paper 56. FAO, Rome.
    """
    # Equation 8: specific heat of air at constant pressure (MJ kg-1 K-1), and
    # the ratio of the molecular weights of water vapour and dry air.
    c_p, epsilon = 1.013e-3, 0.622
    # Equation 6 for the grass reference: C_n (K mm s3 Mg-1 d-1) and C_d
    # (s m-1) fold in its surface resistance of 70 s m-1 and its aerodynamic
    # resistance of 208 / u2 s m-1.
    C_n, C_d = 900.0, 0.34

    time = sole_time_dim(reference_net_radiation, "reference_net_radiation")
    R_n = reference_net_radiation * _MJ_PER_DAY_PER_W
    u_2 = wind_speed
    T = mean_temperature(max_temperature, min_temperature)
    e_s = (
        _saturation_vapour_pressure(max_temperature)
        + _saturation_vapour_pressure(min_temperature)
    ) / 2
    e_a = _actual_vapour_pressure(max_temperature, min_temperature, vpd)
    Delta = _saturation_slope(T)
    gamma = c_p * (pressure / 1000) / (epsilon * LATENT_HEAT)

    radiative = MM_PER_MJ * Delta * R_n
    aerodynamic = gamma * C_n / (T + _ZERO_CELSIUS) * u_2 * (e_s - e_a)
    ET_0 = (radiative + aerodynamic) / (Delta + gamma * (1 + C_d * u_2))
    return ET_0.clip(min=0.0).transpose(time, ...)
