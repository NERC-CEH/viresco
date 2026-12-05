---
title: Drivers
icon: lucide/git-merge
---

# Drivers

<!-- stub: what a driver is for, from the point of view of someone whose dataset does not have the variable a model wants. -->

- A driver derives a forcing variable from what a dataset distributes: VPD from humidity, PPFD from shortwave, pressure from elevation, daily series from coarser ones.
- Variants differ only in the data they start from; variants that disagree about the science are a [model](index.md).
- A driver never reads a model's output; that is a [coupling](couplings.md).
- Enable one with a section named after it, e.g. `[humidity]`.
- Load the variable from a file or enable its driver, not both.
- Units are checked, never converted: convert ERA5 kelvin and accumulated `ssrd` where the data enters, e.g. with [`xarray_annotated.units.convert`](https://jmarshrossney.github.io/xarray-annotated).

```toml
[humidity]
vpd_from = "specific_humidity"

[radiation]

[pressure]

[interpolate]

# fapar and co2 at a coarser step; the suffix gives the names interpolate reads.
[inputs.weekly]
path = "inputs/composites.nc"
suffix = "_coarse"
vars = ["co2", "fapar"]
```

--8<-- "docs_tools/_generated/drivers.md"
