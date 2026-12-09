"""Interception of precipitation by the canopy.

A canopy holds some precipitation on its leaves and stems, and that water
evaporates without reaching the soil. Because it evaporates, it uses part of the
surface's evaporative demand, so interception also decides how much demand is
left for the soil and the plants: `residual_evaporative_demand`, crop
evapotranspiration less interception evaporation. A soil water model consumes
`throughfall` and `residual_evaporative_demand`, and so sits downstream of any
choice made here.

The config key `interception_from` chooses the variant. Only `"none"` exists so
far: no interception, so throughfall is precipitation and the whole demand is
left. It is a default variant standing for a process not yet modelled
(`docs/adr/0004-assumptions-are-variants.md`); interception from observed leaf
or plant area index is planned as another value of the same key.
"""

from typing import Annotated, TypedDict

import xarray as xr
from catena.io import sole_time_dim
from hamilton.function_modifiers import config, extract_fields
from xarray import DataArray
from xarray_annotated import Unit, check_annotations, stamp_output_units

from ..temporal import DAILY

DOMAIN = "water"
"""The process this model represents; see `viresco.registry.DOMAINS`."""

_OTHER_INTERCEPTIONS: list[str] = []
"""The non-default `interception_from` values; none exist yet."""


class InterceptionOut(TypedDict):
    """Outputs of the `interception` node, at daily resolution."""

    throughfall: Annotated[DataArray, Unit("mm d-1"), DAILY]
    """Precipitation reaching the soil (millimetres per day)."""
    interception_evaporation: Annotated[DataArray, Unit("mm d-1"), DAILY]
    """Evaporation of water held by the canopy, at most the crop
    evapotranspiration (millimetres per day)."""
    residual_evaporative_demand: Annotated[DataArray, Unit("mm d-1"), DAILY]
    """Crop evapotranspiration less interception evaporation: the demand left
    for the soil and the plants (millimetres per day)."""


@config.when_not_in(interception_from=_OTHER_INTERCEPTIONS)
@extract_fields()
@check_annotations
@stamp_output_units(overwrite=True)
def interception__none(
    precipitation: Annotated[DataArray, Unit("mm d-1"), DAILY],
    crop_evapotranspiration: Annotated[DataArray, Unit("mm d-1"), DAILY],
    *,
    interception_from: str = "none",
) -> InterceptionOut:
    """No interception: all precipitation reaches the soil.

    This is an assumption, not a model of the canopy: it says the canopy holds
    no water, so none of the evaporative demand is spent on intercepted water.
    It is the default until interception from observed vegetation exists.

    Parameters
    ----------
    precipitation
        Daily precipitation (millimetres per day).
    crop_evapotranspiration
        Daily crop evapotranspiration, the surface's evaporative demand
        (millimetres per day).

    Other Parameters
    ----------------
    interception_from
        How interception is found. `"none"`, the only value so far, sets it
        to zero. Written into generated configs so the assumption is visible
        there.

    Returns
    -------
    InterceptionOut
        Dictionary of daily outputs: `throughfall`, `interception_evaporation`
        and `residual_evaporative_demand`. See `InterceptionOut` for
        per-output detail.

    Raises
    ------
    ValueError
        If `interception_from` names a variant that does not exist.
    """
    if interception_from != "none":
        raise ValueError(
            f"interception_from = {interception_from!r} is not a variant; "
            f"the only one is 'none'"
        )
    time = sole_time_dim(precipitation, "precipitation")
    return {
        "throughfall": precipitation.copy(deep=False).transpose(time, ...),
        "interception_evaporation": xr.zeros_like(precipitation).transpose(time, ...),
        "residual_evaporative_demand": crop_evapotranspiration.copy(
            deep=False
        ).transpose(time, ...),
    }
