"""Evaporative demand of the surface, from reference evapotranspiration.

FAO-56 (Allen et al. 1998) separates the weather's demand from the surface's
response. Reference evapotranspiration ET0, `reference_evapotranspiration`, is
the demand on a hypothetical grass surface; a crop coefficient Kc,
`crop_coefficient`, scales it to the surface at hand, giving crop
evapotranspiration ETc = Kc ET0, `crop_evapotranspiration`. FAO-56 calls it crop
evapotranspiration for any vegetated surface, and so does viresco.

The config key `crop_coefficient_from` chooses how Kc is found. Only
`"reference"` exists so far, which sets Kc to 1: the surface is assumed to be
FAO-56's reference grass. It is a default variant standing for a process not
yet modelled (`docs/adr/0004-assumptions-are-variants.md`); a crop coefficient
from observed leaf area index is planned as another value of the same key.
ET0 itself is an input: read from data, or produced by a model of its own such
as `viresco.models.penman_monteith` or `viresco.models.hargreaves`.
"""

from typing import Annotated

import xarray as xr
from catena.io import sole_time_dim
from hamilton.function_modifiers import config
from xarray import DataArray
from xarray_annotated import Unit, check_annotations, stamp_output_units

from ..temporal import DAILY

DOMAIN = "water"
"""The process this model represents; see `viresco.registry.DOMAINS`."""

_OTHER_CROP_COEFFICIENTS: list[str] = []
"""The non-default `crop_coefficient_from` values; none exist yet."""


@config.when_not_in(crop_coefficient_from=_OTHER_CROP_COEFFICIENTS)
@check_annotations
@stamp_output_units(overwrite=True)
def crop_coefficient__reference(
    reference_evapotranspiration: Annotated[DataArray, Unit("mm d-1"), DAILY],
    *,
    crop_coefficient_from: str = "reference",
) -> Annotated[DataArray, Unit("1"), DAILY]:
    """Crop coefficient of 1: the surface is FAO-56's reference grass.

    This is an assumption, not a model of the surface: it says the surface
    loses water as a well-watered, 0.12 m grass sward would. It is the default
    until a crop coefficient from observed vegetation exists.

    Parameters
    ----------
    reference_evapotranspiration
        Daily reference evapotranspiration, ET0 (millimetres per day); read for
        its grid and calendar only.

    Other Parameters
    ----------------
    crop_coefficient_from
        How the crop coefficient is found. `"reference"`, the only value so
        far, sets it to 1. Written into generated configs so the assumption is
        visible there.

    Raises
    ------
    ValueError
        If `crop_coefficient_from` names a variant that does not exist.
    """
    if crop_coefficient_from != "reference":
        raise ValueError(
            f"crop_coefficient_from = {crop_coefficient_from!r} is not a "
            f"variant; the only one is 'reference'"
        )
    time = sole_time_dim(reference_evapotranspiration, "reference_evapotranspiration")
    return xr.ones_like(reference_evapotranspiration).transpose(time, ...)


@check_annotations
@stamp_output_units(overwrite=True)
def crop_evapotranspiration(
    reference_evapotranspiration: Annotated[DataArray, Unit("mm d-1"), DAILY],
    crop_coefficient: Annotated[DataArray, Unit("1"), DAILY],
) -> Annotated[DataArray, Unit("mm d-1"), DAILY]:
    """Crop evapotranspiration, ETc = Kc ET0: the surface's evaporative demand.

    Parameters
    ----------
    reference_evapotranspiration
        Daily reference evapotranspiration, ET0 (millimetres per day).
    crop_coefficient
        Daily crop coefficient, Kc (dimensionless).
    """
    time = sole_time_dim(reference_evapotranspiration, "reference_evapotranspiration")
    return (crop_coefficient * reference_evapotranspiration).transpose(time, ...)
