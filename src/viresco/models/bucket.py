"""A daily single-layer bucket model of soil water.

The water balance of SatTerC's weekly soil-moisture-model, run daily, without
its biomass, interception and frozen-week terms, and driven by a potential
evapotranspiration input rather than a degree-day estimate. It is the simplest
alternative to `viresco.models.splash`: it shares SPLASH's output names, so one
replaces the other in a pipeline, and it takes potential evapotranspiration
from data or from another model instead of computing it from radiation.
"""

from typing import Annotated, TypedDict, cast

import numpy as np
import xarray as xr
from catena.io import sole_time_dim
from hamilton.function_modifiers import extract_fields
from numpy.typing import NDArray
from xarray import DataArray
from xarray_annotated import Unit, check_annotations, stamp_output_units

from ..temporal import DAILY, time_behaviour

DOMAIN = "water"
"""The process this model represents; see `viresco.registry.DOMAINS`."""


class BucketOut(TypedDict):
    """Outputs of the `bucket` node, at daily resolution."""

    soil_moisture: Annotated[DataArray, Unit("mm"), DAILY]
    """Water in the store at the end of the day (millimetres)."""
    actual_evapotranspiration: Annotated[DataArray, Unit("mm d-1"), DAILY]
    """Evapotranspiration drawn from the store (millimetres per day)."""
    runoff: Annotated[DataArray, Unit("mm"), DAILY]
    """Precipitation that does not enter the store over the day, surface runoff
    and overflow together (millimetres, an amount rather than a rate, as
    SPLASH's `runoff` is)."""
    drainage: Annotated[DataArray, Unit("mm d-1"), DAILY]
    """Water draining from the store above field capacity (millimetres per
    day)."""


_OUTPUT_NAMES = tuple(BucketOut.__annotations__)


def _bucket_kernel(
    precipitation: NDArray[np.float64],
    potential_evapotranspiration: NDArray[np.float64],
    max_soil_moisture: NDArray[np.float64],
    initial_soil_moisture: NDArray[np.float64],
    *,
    drainage_coefficient: float,
    field_capacity_fraction: float,
    max_runoff_fraction: float,
    runoff_exponent: float,
    stress_exponent: float,
) -> tuple[NDArray[np.float64], ...]:
    """Step the store along the last axis; every other axis is independent."""
    store, aet, runoff, drainage = (np.empty(precipitation.shape) for _ in range(4))
    capacity = max_soil_moisture
    field_capacity = field_capacity_fraction * capacity
    s = np.clip(initial_soil_moisture, 0.0, capacity)
    for t in range(precipitation.shape[-1]):
        p = precipitation[..., t]
        surface = max_runoff_fraction * (s / capacity) ** runoff_exponent * p
        excess = np.maximum(s + p - surface - capacity, 0.0)
        runoff[..., t] = surface + excess
        s = s + p - runoff[..., t]
        stress = (s / capacity) ** stress_exponent
        aet[..., t] = np.minimum(potential_evapotranspiration[..., t] * stress, s)
        s = s - aet[..., t]
        drainage[..., t] = drainage_coefficient * np.maximum(s - field_capacity, 0.0)
        s = s - drainage[..., t]
        store[..., t] = s
    return store, aet, runoff, drainage


@extract_fields()
@time_behaviour("stateful")
@check_annotations
@stamp_output_units
def bucket(
    precipitation: Annotated[DataArray, Unit("mm d-1"), DAILY],
    potential_evapotranspiration: Annotated[DataArray, Unit("mm d-1"), DAILY],
    max_soil_moisture: Annotated[DataArray, Unit("mm")],
    initial_soil_moisture: Annotated[DataArray, Unit("mm")],
    *,
    bucket_drainage_coefficient: float = 0.015,
    bucket_field_capacity_fraction: float = 0.7,
    bucket_max_runoff_fraction: float = 0.45,
    bucket_runoff_exponent: float = 2.0,
    bucket_stress_exponent: float = 1.4,
) -> BucketOut:
    r"""Run the bucket over the time dimension, independently everywhere else.

    Each day, from the store $S_{t-1}$ with capacity $S_{\max}$: surface runoff
    $Q_s = r_{\max} (S_{t-1}/S_{\max})^{\gamma} P$, and overflow of what would
    overfill the store; evapotranspiration
    $E_a = \min(E_p (S^{+}/S_{\max})^{\beta}, S^{+})$ from the store $S^{+}$
    after infiltration; then drainage $D = k_d \max(S - \phi_{fc} S_{\max}, 0)$.

    Parameters
    ----------
    precipitation
        Gap-free daily precipitation, $P$ (millimetres per day).
    potential_evapotranspiration
        Gap-free daily potential evapotranspiration, $E_p$ (millimetres per
        day).
    max_soil_moisture
        Capacity of the store, $S_{\max}$ (millimetres).
    initial_soil_moisture
        The store on the day before the first date (millimetres), clipped to
        between 0 and `max_soil_moisture`.

    Other Parameters
    ----------------
    bucket_drainage_coefficient
        Fraction of the water above field capacity that drains each day,
        $k_d$. The default is soil-moisture-model's weekly 0.10, made daily.
    bucket_field_capacity_fraction
        Field capacity as a fraction of capacity, $\phi_{fc}$.
    bucket_max_runoff_fraction
        Fraction of precipitation that runs off when the store is full,
        $r_{\max}$.
    bucket_runoff_exponent
        Exponent of relative storage in the runoff fraction, $\gamma$.
    bucket_stress_exponent
        Exponent of relative storage in the evapotranspiration stress, $\beta$.

    Returns
    -------
    BucketOut
        Dictionary of daily outputs: `soil_moisture`,
        `actual_evapotranspiration`, `runoff` and `drainage`. See `BucketOut`
        for per-output detail.

    Raises
    ------
    ValueError
        If a fraction setting is outside 0 to 1.
    """
    for name, value in [
        ("bucket_drainage_coefficient", bucket_drainage_coefficient),
        ("bucket_field_capacity_fraction", bucket_field_capacity_fraction),
        ("bucket_max_runoff_fraction", bucket_max_runoff_fraction),
    ]:
        if not 0 <= value <= 1:
            raise ValueError(f"{name} must be between 0 and 1, got {value}")
    time = sole_time_dim(precipitation, "precipitation")
    outputs = xr.apply_ufunc(
        _bucket_kernel,
        precipitation,
        potential_evapotranspiration,
        max_soil_moisture,
        initial_soil_moisture,
        input_core_dims=[[time], [time], [], []],
        output_core_dims=[[time]] * len(_OUTPUT_NAMES),
        kwargs={
            "drainage_coefficient": bucket_drainage_coefficient,
            "field_capacity_fraction": bucket_field_capacity_fraction,
            "max_runoff_fraction": bucket_max_runoff_fraction,
            "runoff_exponent": bucket_runoff_exponent,
            "stress_exponent": bucket_stress_exponent,
        },
        dask="parallelized",
        keep_attrs=False,
        output_dtypes=[float] * len(_OUTPUT_NAMES),
    )
    time_coord = precipitation.coords[time]
    return cast(
        BucketOut,
        {
            name: da.assign_coords({time: time_coord}).transpose(time, ...)
            for name, da in zip(_OUTPUT_NAMES, outputs, strict=True)
        },
    )
