"""Soil hydraulic properties from texture, by pedotransfer functions.

A pedotransfer function estimates properties that are rarely measured, here the
soil's water retention, from ones that are mapped widely: sand and clay
content, as SoilGrids distributes them. This module computes the Brooks-Corey
(Campbell) retention curve's parameters, the saturated hydraulic conductivity,
and the water content at field capacity and at the wilting point, which a soil
water model needs to size its store.

The config key `hydraulics_from` chooses the function. Only `"cosby"`, the
multivariate regressions of Cosby et al. (1984), exists so far; others are to
produce the same names.

Two more nodes connect the soil to the water models:

- `rooting_depth`, the depth the roots draw water from. `rooting_depth_from =
  "constant"`, the default, assumes one depth everywhere
  (`docs/adr/0004-assumptions-are-variants.md`); `"data"` turns that node off,
  so `rooting_depth` is read as an input.
- `max_soil_moisture`, the plant-available water at field capacity, which
  SPLASH and the bucket read. It has no default: `max_soil_moisture_from =
  "pedotransfer"` selects it, so a pipeline reading `max_soil_moisture` from a
  file is unaffected by loading this module.
"""

from typing import Annotated, TypedDict

import numpy as np
import xarray as xr
from hamilton.function_modifiers import config, extract_fields
from xarray import DataArray
from xarray_annotated import Unit, check_annotations, stamp_output_units

DOMAIN = "soil properties"
"""The process this model represents; see `viresco.registry.DOMAINS`."""

_OTHER_HYDRAULICS: list[str] = []
"""The non-default `hydraulics_from` values; none exist yet."""

_OTHER_ROOTING_DEPTHS = ["data"]
"""The non-default `rooting_depth_from` values."""

_METRES_HEAD_PER_KPA = 1e3 / (1000.0 * 9.80665)
"""Height of a water column, m, whose pressure is 1 kPa: 1e3 Pa over the
density of water (kg m-3) times standard gravity (m s-2)."""

_MM_PER_DAY_PER_INCH_PER_HOUR = 25.4 * 24
"""Cosby et al. give the saturated hydraulic conductivity in inches per hour."""


class BrooksCoreyOut(TypedDict):
    """Outputs of the `pedotransfer` node: a Brooks-Corey fit."""

    saturated_water_content: Annotated[DataArray, Unit("m3 m-3")]
    """Volumetric water content at saturation, the porosity available to
    water (cubic metres per cubic metre)."""
    saturated_hydraulic_conductivity: Annotated[DataArray, Unit("mm d-1")]
    """Hydraulic conductivity of the saturated soil (millimetres per day)."""
    brooks_corey_b: Annotated[DataArray, Unit("1")]
    """Exponent b of the retention curve, the inverse of the pore-size index
    (dimensionless)."""
    saturated_matric_potential: Annotated[DataArray, Unit("m")]
    """Matric potential at saturation, the air-entry potential, as a negative
    head of water (metres)."""


def _silt_content(sand_content: DataArray, clay_content: DataArray) -> DataArray:
    """Silt as the remainder of the texture, after checking the texture is one.

    Raises
    ------
    ValueError
        If sand or clay is outside 0 to 100 percent, or they sum to more.
    """
    for name, content in (
        ("sand_content", sand_content),
        ("clay_content", clay_content),
    ):
        if ((content < 0) | (content > 100)).any():
            raise ValueError(f"{name} must be between 0 and 100 percent")
    if (sand_content + clay_content > 100).any():
        raise ValueError(
            "sand_content and clay_content sum to more than 100 percent at "
            f"{int((sand_content + clay_content > 100).sum())} cells"
        )
    return 100 - sand_content - clay_content


@config.when_not_in(hydraulics_from=_OTHER_HYDRAULICS)
@extract_fields()
@check_annotations
@stamp_output_units(overwrite=True)
def pedotransfer__cosby(
    sand_content: Annotated[DataArray, Unit("percent")],
    clay_content: Annotated[DataArray, Unit("percent")],
    *,
    hydraulics_from: str = "cosby",
) -> BrooksCoreyOut:
    r"""Brooks-Corey parameters by the regressions of Cosby et al. (1984).

    The multivariate regressions of their Table 4, on sand content $S$, clay
    content $C$ and silt content $Z = 100 - S - C$, all in percent:

    $$
    \begin{aligned}
    b &= 3.10 + 0.157 \, C - 0.003 \, S \\
    \log_{10} |\psi_s| &= 1.54 - 0.0095 \, S + 0.0063 \, Z \\
    \theta_s &= (50.5 - 0.142 \, S - 0.037 \, C) / 100 \\
    \log_{10} K_s &= -0.60 + 0.0126 \, S - 0.0064 \, C
    \end{aligned}
    $$

    with $|\psi_s|$ in centimetres of water and $K_s$ in inches per hour,
    converted here to metres and millimetres per day.

    Parameters
    ----------
    sand_content
        Sand content of the soil (percent by mass).
    clay_content
        Clay content of the soil (percent by mass).

    Other Parameters
    ----------------
    hydraulics_from
        The pedotransfer function. `"cosby"`, the only value so far, is this
        one.

    Returns
    -------
    BrooksCoreyOut
        Dictionary of `saturated_water_content`,
        `saturated_hydraulic_conductivity`, `brooks_corey_b` and
        `saturated_matric_potential`. See `BrooksCoreyOut` for per-output
        detail.

    Raises
    ------
    ValueError
        If `hydraulics_from` names a variant that does not exist, or the
        texture is not one (see Notes).

    Notes
    -----
    Sand or clay outside 0 to 100 percent, or summing to more, raises rather
    than returning NaN, since it means the inputs are in the wrong unit or
    mislabelled. NaN texture, as over water, gives NaN.

    The regressions were fitted to the mean properties of 11 USDA texture
    classes, from 1448 samples; they extrapolate poorly to organic soils.

    References
    ----------
    Cosby, B. J., Hornberger, G. M., Clapp, R. B. and Ginn, T. R. (1984). A
    statistical exploration of the relationships of soil moisture
    characteristics to the physical properties of soils. Water Resources
    Research 20(6), 682-690.
    """
    if hydraulics_from != "cosby":
        raise ValueError(
            f"hydraulics_from = {hydraulics_from!r} is not a variant; "
            f"the only one is 'cosby'"
        )
    S, C = sand_content, clay_content
    Z = _silt_content(S, C)
    # Table 4: each regression's intercept and slopes on percent sand, silt and
    # clay.
    b = 3.10 + 0.157 * C - 0.003 * S
    log_psi_s_cm = 1.54 - 0.0095 * S + 0.0063 * Z
    theta_s_percent = 50.5 - 0.142 * S - 0.037 * C
    log_K_s_inch_per_hour = -0.60 + 0.0126 * S - 0.0064 * C
    return {
        "saturated_water_content": theta_s_percent / 100,
        "saturated_hydraulic_conductivity": 10**log_K_s_inch_per_hour
        * _MM_PER_DAY_PER_INCH_PER_HOUR,
        "brooks_corey_b": b,
        "saturated_matric_potential": -(10**log_psi_s_cm) / 100,
    }


def _brooks_corey_water_content(
    potential_kpa: float,
    saturated_water_content: DataArray,
    brooks_corey_b: DataArray,
    saturated_matric_potential: DataArray,
) -> DataArray:
    r"""Water content where the matric potential is `potential_kpa`.

    The Brooks-Corey curve in Campbell's form, $\theta = \theta_s
    (\psi / \psi_s)^{-1/b}$, saturated where $\psi$ is above the air-entry
    potential $\psi_s$.
    """
    if potential_kpa >= 0:
        raise ValueError(
            f"a matric potential must be negative, got {potential_kpa} kPa"
        )
    psi = potential_kpa * _METRES_HEAD_PER_KPA
    ratio = (psi / saturated_matric_potential).clip(min=1.0)
    return saturated_water_content * ratio ** (-1 / brooks_corey_b)


@check_annotations
@stamp_output_units(overwrite=True)
def field_capacity(
    saturated_water_content: Annotated[DataArray, Unit("m3 m-3")],
    brooks_corey_b: Annotated[DataArray, Unit("1")],
    saturated_matric_potential: Annotated[DataArray, Unit("m")],
    *,
    field_capacity_potential: float = -33.0,
) -> Annotated[DataArray, Unit("m3 m-3")]:
    r"""Volumetric water content at field capacity, from the retention curve.

    The Brooks-Corey curve, $\theta = \theta_s (\psi / \psi_s)^{-1/b}$, at the
    potential conventionally taken as field capacity, -33 kPa.

    Parameters
    ----------
    saturated_water_content
        Volumetric water content at saturation (cubic metres per cubic metre).
    brooks_corey_b
        Exponent b of the retention curve (dimensionless).
    saturated_matric_potential
        Air-entry matric potential, as a negative head (metres).

    Other Parameters
    ----------------
    field_capacity_potential
        The matric potential at field capacity (kilopascals, negative). -10 kPa
        is also used, for sandy soils.

    Raises
    ------
    ValueError
        If `field_capacity_potential` is not negative.
    """
    return _brooks_corey_water_content(
        field_capacity_potential,
        saturated_water_content,
        brooks_corey_b,
        saturated_matric_potential,
    )


@check_annotations
@stamp_output_units(overwrite=True)
def wilting_point(
    saturated_water_content: Annotated[DataArray, Unit("m3 m-3")],
    brooks_corey_b: Annotated[DataArray, Unit("1")],
    saturated_matric_potential: Annotated[DataArray, Unit("m")],
    *,
    wilting_point_potential: float = -1500.0,
) -> Annotated[DataArray, Unit("m3 m-3")]:
    r"""Volumetric water content at the wilting point, from the retention curve.

    The Brooks-Corey curve, $\theta = \theta_s (\psi / \psi_s)^{-1/b}$, at the
    potential conventionally taken as the permanent wilting point, -1500 kPa.

    Parameters
    ----------
    saturated_water_content
        Volumetric water content at saturation (cubic metres per cubic metre).
    brooks_corey_b
        Exponent b of the retention curve (dimensionless).
    saturated_matric_potential
        Air-entry matric potential, as a negative head (metres).

    Other Parameters
    ----------------
    wilting_point_potential
        The matric potential at the wilting point (kilopascals, negative).

    Raises
    ------
    ValueError
        If `wilting_point_potential` is not negative.
    """
    return _brooks_corey_water_content(
        wilting_point_potential,
        saturated_water_content,
        brooks_corey_b,
        saturated_matric_potential,
    )


@config.when_not_in(rooting_depth_from=_OTHER_ROOTING_DEPTHS)
@check_annotations
@stamp_output_units(overwrite=True)
def rooting_depth__constant(
    clay_content: Annotated[DataArray, Unit("percent")],
    *,
    rooting_depth_from: str = "constant",
    constant_rooting_depth: float = 1.0,
) -> Annotated[DataArray, Unit("m")]:
    """Constant rooting depth, for a pipeline with no root data.

    This is an assumption, not a measurement: one depth everywhere, from which
    the roots draw water. 1 m is within FAO-56's range for grass, 0.5 to 1.5 m.

    Parameters
    ----------
    clay_content
        Clay content of the soil (percent); read for its grid only.

    Other Parameters
    ----------------
    rooting_depth_from
        Where rooting depth comes from. `"constant"` is this node; `"data"`
        turns it off, so `rooting_depth` is read as an input. Written into
        generated configs so the assumption is visible there.
    constant_rooting_depth
        The rooting depth (metres), greater than 0.

    Raises
    ------
    ValueError
        If `rooting_depth_from` names a variant that does not exist, or the
        depth is not positive.
    """
    if rooting_depth_from != "constant":
        raise ValueError(
            f"rooting_depth_from = {rooting_depth_from!r} is not a variant; "
            f"the variants are 'constant' and 'data'"
        )
    if not constant_rooting_depth > 0:
        raise ValueError(
            f"constant_rooting_depth must be positive, got {constant_rooting_depth}"
        )
    return xr.full_like(clay_content, constant_rooting_depth, dtype=np.float64)


@config.when(max_soil_moisture_from="pedotransfer")
@check_annotations
@stamp_output_units(overwrite=True)
def max_soil_moisture__pedotransfer(
    field_capacity: Annotated[DataArray, Unit("m3 m-3")],
    wilting_point: Annotated[DataArray, Unit("m3 m-3")],
    rooting_depth: Annotated[DataArray, Unit("m")],
) -> Annotated[DataArray, Unit("mm")]:
    r"""Plant-available water at field capacity, over the rooting depth.

    $(\theta_{fc} - \theta_{wp}) \, z$, the meaning ADR 0004 gives
    `max_soil_moisture` in every model that reads it.

    Parameters
    ----------
    field_capacity
        Volumetric water content at field capacity (cubic metres per cubic
        metre).
    wilting_point
        Volumetric water content at the wilting point (cubic metres per cubic
        metre).
    rooting_depth
        Depth the roots draw water from (metres).

    See Also
    --------
    viresco.models.bucket : Sizes its store from this.
    viresco.models.splash : Takes this as its bucket size.
    """
    millimetres_per_metre = 1000
    return (field_capacity - wilting_point) * rooting_depth * millimetres_per_metre
