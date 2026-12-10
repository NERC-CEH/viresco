"""A daily single-layer bucket model of soil water.

The water balance of SatTerC's weekly soil-moisture-model, run daily, and the
simplest alternative to `viresco.models.splash`: it shares SPLASH's output
names, so one replaces the other in a pipeline. It computes no evaporative
demand of its own. Demand and the water reaching the soil come from
`viresco.models.crop_coefficient` and `viresco.models.interception`, whose
default variants make the grass-reference and no-interception assumptions
explicit (ADR 0004).

The store is measured from the wilting point, so `max_soil_moisture` is the
plant-available water at field capacity, as it is to SPLASH. The store can hold
more than that, up to `max_soil_moisture / bucket_field_capacity_fraction`, and
the water above field capacity drains.

Dropped from soil-moisture-model, each left to another module or not modelled:

- its degree-day potential evapotranspiration, replaced by FAO-56 reference
  evapotranspiration, from data, `viresco.models.penman_monteith` or
  `viresco.models.hargreaves`;
- interception and the biomass terms, which scale evaporation with vegetation
  (`viresco.models.interception` and the crop coefficient, with observed leaf
  area in later variants);
- the root-uptake factor, which the crop coefficient replaces;
- the clay adjustment to capacity, replaced by `viresco.models.pedotransfer`,
  which sets `max_soil_moisture` and, with `bucket_field_capacity_from =
  "pedotransfer"`, the field-capacity fraction;
- frozen weeks, which need a snow and soil-frost model.

The defaults of the runoff fraction, its exponent and the stress exponent are
soil-moisture-model's weekly calibrations, untested at a daily step. Its weekly
drainage fraction, 0.10, is made daily as 1 - 0.9^(1/7) = 0.015.
"""

from typing import Annotated, TypedDict, cast

import numpy as np
import xarray as xr
from catena.io import sole_time_dim
from hamilton.function_modifiers import config, extract_fields
from numpy.typing import NDArray
from xarray import DataArray
from xarray_annotated import Unit, check_annotations, stamp_output_units

from ..temporal import DAILY, time_behaviour

DOMAIN = "water"
"""The process this model represents; see `viresco.registry.DOMAINS`."""

_DAYS_PER_SPINUP_YEAR = 365

_OTHER_FIELD_CAPACITIES = ["pedotransfer"]
_OTHER_INITS = ["prescribed"]


class BucketOut(TypedDict):
    """Outputs of the `bucket` node, at daily resolution."""

    soil_moisture: Annotated[DataArray, Unit("mm"), DAILY]
    """Water in the store above the wilting point at the end of the day
    (millimetres)."""
    actual_evapotranspiration: Annotated[DataArray, Unit("mm d-1"), DAILY]
    """Evapotranspiration drawn from the store (millimetres per day)."""
    runoff: Annotated[DataArray, Unit("mm"), DAILY]
    """Throughfall that does not enter the store over the day, surface runoff
    and overflow together (millimetres, an amount rather than a rate, as
    SPLASH's `runoff` is)."""
    drainage: Annotated[DataArray, Unit("mm d-1"), DAILY]
    """Water draining from the store above field capacity (millimetres per
    day)."""


_OUTPUT_NAMES = tuple(BucketOut.__annotations__)


@config.when_not_in(bucket_field_capacity_from=_OTHER_FIELD_CAPACITIES)
@check_annotations
@stamp_output_units(overwrite=True)
def bucket_field_capacity_fraction__constant(
    *,
    bucket_field_capacity_from: str = "constant",
    bucket_constant_field_capacity_fraction: float = 0.7,
) -> Annotated[DataArray, Unit("1")]:
    r"""Field capacity as one fraction of the full store, the same everywhere.

    The fraction $\phi_{fc}$ of the full store's plant-available water that
    the soil holds against drainage. soil-moisture-model's 0.7 stands in for
    the soil's own, which `bucket_field_capacity_fraction__pedotransfer`
    estimates from its retention curve.

    Other Parameters
    ----------------
    bucket_field_capacity_from
        The variant computing the fraction; `"constant"` is this one, and
        `"pedotransfer"` the other.
    bucket_constant_field_capacity_fraction
        The fraction, $\phi_{fc}$, greater than 0 and at most 1.

    Returns
    -------
    DataArray
        Field capacity as a fraction of the full store, with no dimensions.

    Raises
    ------
    ValueError
        If `bucket_field_capacity_from` names no variant, or the fraction is
        outside its range.
    """
    if bucket_field_capacity_from != "constant":
        raise ValueError(
            f"Unknown bucket_field_capacity_from {bucket_field_capacity_from!r}; "
            "expected 'constant' or 'pedotransfer'."
        )
    if not 0 < bucket_constant_field_capacity_fraction <= 1:
        raise ValueError(
            "bucket_constant_field_capacity_fraction must be greater than 0 and at "
            f"most 1, got {bucket_constant_field_capacity_fraction}"
        )
    return xr.DataArray(float(bucket_constant_field_capacity_fraction))


@config.when(bucket_field_capacity_from="pedotransfer")
@check_annotations
@stamp_output_units(overwrite=True)
def bucket_field_capacity_fraction__pedotransfer(
    field_capacity: Annotated[DataArray, Unit("m3 m-3")],
    wilting_point: Annotated[DataArray, Unit("m3 m-3")],
    saturated_water_content: Annotated[DataArray, Unit("m3 m-3")],
) -> Annotated[DataArray, Unit("1")]:
    r"""Field capacity as a fraction of the full store, from the soil's curve.

    $\phi_{fc} = (\theta_{fc} - \theta_{wp}) / (\theta_s - \theta_{wp})$:
    the plant-available water at field capacity over that at saturation, so
    the full store is the soil's saturated plant-available water.

    Parameters
    ----------
    field_capacity
        Volumetric water content at field capacity (cubic metres per cubic
        metre).
    wilting_point
        Volumetric water content at the wilting point (cubic metres per cubic
        metre).
    saturated_water_content
        Volumetric water content at saturation (cubic metres per cubic metre).

    See Also
    --------
    viresco.models.pedotransfer : Produces all three inputs.
    """
    return (field_capacity - wilting_point) / (saturated_water_content - wilting_point)


@config.when_not_in(bucket_init_method=_OTHER_INITS)
def bucket_init_inputs__spinup(
    *, bucket_init_method: str = "spinup"
) -> dict[str, DataArray]:
    """No extra inputs, for `bucket_init_method = "spinup"`.

    Other Parameters
    ----------------
    bucket_init_method
        How the store starts: `"spinup"`, from `bucket_spinup_years` cycles of
        the first year, or `"prescribed"`, from `initial_soil_moisture`.

    Raises
    ------
    ValueError
        If `bucket_init_method` names no variant. Without this a misspelt
        `prescribed` would silently select `spinup`.
    """
    if bucket_init_method != "spinup":
        raise ValueError(
            f"Unknown bucket_init_method {bucket_init_method!r}; "
            f"expected one of 'spinup', {', '.join(map(repr, _OTHER_INITS))}."
        )
    return {}


@config.when_in(bucket_init_method=_OTHER_INITS)
@check_annotations
def bucket_init_inputs__prescribed(
    initial_soil_moisture: Annotated[DataArray, Unit("mm")],
) -> dict[str, DataArray]:
    """Supply the starting state, for `bucket_init_method = "prescribed"`.

    Parameters
    ----------
    initial_soil_moisture
        The store on the day before the first date (millimetres), clipped to
        between 0 and the full store.
    """
    return {"initial_soil_moisture": initial_soil_moisture}


def _step(
    s: NDArray[np.float64],
    p: NDArray[np.float64],
    demand: NDArray[np.float64],
    full: NDArray[np.float64],
    field_capacity: NDArray[np.float64],
    stress_level: NDArray[np.float64],
    *,
    drainage_coefficient: float,
    max_runoff_fraction: float,
    runoff_exponent: float,
    stress_exponent: float,
) -> tuple[NDArray[np.float64], ...]:
    """One day: the new store, then evapotranspiration, runoff and drainage."""
    surface = max_runoff_fraction * (s / full) ** runoff_exponent * p
    runoff = surface + np.maximum(s + p - surface - full, 0.0)
    s = s + p - runoff
    relative = np.minimum(s / stress_level, 1.0)
    aet = np.minimum(demand * relative**stress_exponent, s)
    s = s - aet
    drainage = drainage_coefficient * np.maximum(s - field_capacity, 0.0)
    return s - drainage, aet, runoff, drainage


def _bucket_kernel(
    throughfall: NDArray[np.float64],
    demand: NDArray[np.float64],
    max_soil_moisture: NDArray[np.float64],
    field_capacity_fraction: NDArray[np.float64],
    initial_soil_moisture: NDArray[np.float64],
    *,
    spinup_cycles: int,
    stress_reference: str,
    **params: float,
) -> tuple[NDArray[np.float64], ...]:
    """Step the store along the last axis; every other axis is independent."""
    field_capacity = np.asarray(max_soil_moisture, dtype=float)
    full = field_capacity / field_capacity_fraction
    stress_level = full if stress_reference == "full" else field_capacity
    s = np.clip(initial_soil_moisture, 0.0, full)
    spinup_days = min(_DAYS_PER_SPINUP_YEAR, throughfall.shape[-1])
    for _ in range(spinup_cycles):
        for t in range(spinup_days):
            s = _step(
                s,
                throughfall[..., t],
                demand[..., t],
                full,
                field_capacity,
                stress_level,
                **params,
            )[0]
    store, aet, runoff, drainage = (np.empty(throughfall.shape) for _ in range(4))
    for t in range(throughfall.shape[-1]):
        s, aet[..., t], runoff[..., t], drainage[..., t] = _step(
            s,
            throughfall[..., t],
            demand[..., t],
            full,
            field_capacity,
            stress_level,
            **params,
        )
        store[..., t] = s
    return store, aet, runoff, drainage


@extract_fields()
@time_behaviour("stateful")
@check_annotations
@stamp_output_units
def bucket(
    throughfall: Annotated[DataArray, Unit("mm d-1"), DAILY],
    residual_evaporative_demand: Annotated[DataArray, Unit("mm d-1"), DAILY],
    max_soil_moisture: Annotated[DataArray, Unit("mm")],
    bucket_field_capacity_fraction: Annotated[DataArray, Unit("1")],
    bucket_init_inputs: dict[str, DataArray],
    *,
    bucket_spinup_years: int = 1,
    bucket_drainage_coefficient: float = 0.015,
    bucket_max_runoff_fraction: float = 0.45,
    bucket_runoff_exponent: float = 2.0,
    bucket_stress_exponent: float = 1.4,
    bucket_stress_reference: str = "full",
) -> BucketOut:
    r"""Run the bucket over the time dimension, independently everywhere else.

    The store $S$ holds plant-available water up to the full store $S_{full} =
    S_{fc} / \phi_{fc}$, where $S_{fc}$ is `max_soil_moisture`. Each day, from
    $S_{t-1}$: surface runoff $Q_s = r_{\max} (S_{t-1}/S_{full})^{\gamma} P$,
    and overflow of what would overfill the store; evapotranspiration
    $E_a = \min(E_p \min(1, S^{+}/S_{ref})^{\beta}, S^{+})$ from the store
    $S^{+}$ after infiltration, with $S_{ref}$ set by `bucket_stress_reference`;
    then drainage $D = k_d \max(S - S_{fc}, 0)$.

    Parameters
    ----------
    throughfall
        Gap-free daily water reaching the soil, $P$ (millimetres per day).
    residual_evaporative_demand
        Gap-free daily evaporative demand left after interception, $E_p$
        (millimetres per day).
    max_soil_moisture
        Plant-available water at field capacity, $S_{fc}$ (millimetres).
    bucket_field_capacity_fraction
        Field capacity as a fraction of the full store, $\phi_{fc}$.
    bucket_init_inputs
        Extra inputs for the configured `bucket_init_method`: an
        `initial_soil_moisture` when it is `"prescribed"`, else none.

    Other Parameters
    ----------------
    bucket_spinup_years
        Cycles of the first 365 days (or the whole record, if shorter) run from
        field capacity to set the initial store, when `bucket_init_method` is
        `"spinup"`. Zero starts the store at field capacity.
    bucket_drainage_coefficient
        Fraction of the water above field capacity that drains each day,
        $k_d$.
    bucket_max_runoff_fraction
        Fraction of throughfall that runs off when the store is full,
        $r_{\max}$. Zero turns surface runoff off, leaving only overflow.
    bucket_runoff_exponent
        Exponent of relative storage in the runoff fraction, $\gamma$.
    bucket_stress_exponent
        Exponent of relative storage in the evapotranspiration stress, $\beta$.
    bucket_stress_reference
        The store at which stress ends, $S_{ref}$. `"full"`, the default and
        soil-moisture-model's form, is $S_{full}$: evaporation is rationed as
        soon as the store falls below full. `"field_capacity"` is $S_{fc}$:
        evaporation meets demand while water is above field capacity.

    Returns
    -------
    BucketOut
        Dictionary of daily outputs: `soil_moisture`,
        `actual_evapotranspiration`, `runoff` and `drainage`. See `BucketOut`
        for per-output detail.

    Raises
    ------
    ValueError
        If a fraction setting is outside 0 to 1, `bucket_spinup_years` is
        negative, or `bucket_stress_reference` is neither `"full"` nor
        `"field_capacity"`.
    """
    for name, value in [
        ("bucket_drainage_coefficient", bucket_drainage_coefficient),
        ("bucket_max_runoff_fraction", bucket_max_runoff_fraction),
    ]:
        if not 0 <= value <= 1:
            raise ValueError(f"{name} must be between 0 and 1, got {value}")
    if bucket_stress_reference not in ("full", "field_capacity"):
        raise ValueError(
            "bucket_stress_reference must be 'full' or 'field_capacity', "
            f"got {bucket_stress_reference!r}"
        )
    if bucket_spinup_years < 0:
        raise ValueError(
            f"bucket_spinup_years must not be negative, got {bucket_spinup_years}"
        )
    time = sole_time_dim(throughfall, "throughfall")
    initial = bucket_init_inputs.get("initial_soil_moisture")
    outputs = xr.apply_ufunc(
        _bucket_kernel,
        throughfall,
        residual_evaporative_demand,
        max_soil_moisture,
        bucket_field_capacity_fraction,
        max_soil_moisture if initial is None else initial,
        input_core_dims=[[time], [time], [], [], []],
        output_core_dims=[[time]] * len(_OUTPUT_NAMES),
        kwargs={
            "spinup_cycles": bucket_spinup_years if initial is None else 0,
            "drainage_coefficient": bucket_drainage_coefficient,
            "max_runoff_fraction": bucket_max_runoff_fraction,
            "runoff_exponent": bucket_runoff_exponent,
            "stress_exponent": bucket_stress_exponent,
            "stress_reference": bucket_stress_reference,
        },
        dask="parallelized",
        keep_attrs=False,
        output_dtypes=[float] * len(_OUTPUT_NAMES),
    )
    time_coord = throughfall.coords[time]
    return cast(
        BucketOut,
        {
            name: da.assign_coords({time: time_coord}).transpose(time, ...)
            for name, da in zip(_OUTPUT_NAMES, outputs, strict=True)
        },
    )
