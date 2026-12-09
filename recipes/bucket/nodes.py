"""Nodes that turn COSMOS-UK site data into the bucket's forcing.

COSMOS-UK reports daily totals of precipitation and of potential evaporation,
`pe`, which it computes with FAO-56 Penman-Monteith from the site's own
measurements. These nodes restate both as gap-free rates. `pe` stands in for
FAO-56 reference evapotranspiration: it is that equation, but with the site's
measured net radiation rather than a grass reference surface's, so it is close
to the reference over grassland such as Chimney Meadows and higher over darker
surfaces.
"""

from typing import Annotated

import xarray as xr
import xarray_annotated as xra
from catena.io import sole_time_dim
from xarray_annotated import Unit


@xra.check_annotations
@xra.stamp_output_units(overwrite=True)
def precipitation(
    precip: Annotated[xr.DataArray, Unit("mm")],
) -> Annotated[xr.DataArray, Unit("mm d-1")]:
    """Restate daily precipitation totals as a rate, filling gaps with zero.

    The bucket carries its store from one day to the next, so it refuses any gap
    in its forcing.
    """
    return precip.fillna(0)


@xra.check_annotations
@xra.stamp_output_units(overwrite=True)
def reference_evapotranspiration(
    pe: Annotated[xr.DataArray, Unit("mm")],
) -> Annotated[xr.DataArray, Unit("mm d-1")]:
    """Restate COSMOS-UK's daily `pe` totals as a rate, filling gaps linearly.

    Linear interpolation is a poor filler for long winter gaps; regressing `pe`
    on the site's temperature, radiation and humidity does far better. The gaps
    here are short, or in winter, when `pe` is small.
    """
    return pe.interpolate_na(sole_time_dim(pe, "pe"))


@xra.check_annotations
@xra.stamp_output_units(overwrite=True)
def max_soil_moisture(
    *,
    uniform_max_soil_moisture: float = 105.0,
) -> Annotated[xr.DataArray, Unit("mm")]:
    """Plant-available water at field capacity, one value for every site.

    105 mm is 0.7 of 150 mm, the whole-store capacity that scored best
    uncalibrated at Chimney Meadows when the bucket was sized by its full store.
    """
    return xr.DataArray(uniform_max_soil_moisture)
