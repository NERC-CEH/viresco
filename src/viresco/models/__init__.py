"""Carbon-cycle model modules for catena pipelines.

Each module here is an ordinary catena "bring your own module": a set of plain
functions whose names are node names and whose parameter names are upstream node
names, with units and frequency contracts declared on the signatures.

viresco registers all of them under catena's `catena.modules` entry-point
group, so a config names one by its section alone and needs no
`_import_path`:

```toml
[rothc]
rothc_spinup_years = 1
```

The section name is the module name: `acm`, `bucket`, `crop_coefficient`,
`interception`, `penman_monteith`, `hargreaves`, `pedotransfer`, `splash`, `pmodel`,
`sgam` and `rothc`.
"""

from . import (
    acm,
    bucket,
    crop_coefficient,
    hargreaves,
    interception,
    pedotransfer,
    penman_monteith,
    pmodel,
    rothc,
    sgam,
    splash,
)

__all__ = [
    "acm",
    "bucket",
    "crop_coefficient",
    "hargreaves",
    "interception",
    "pedotransfer",
    "penman_monteith",
    "pmodel",
    "rothc",
    "sgam",
    "splash",
]
