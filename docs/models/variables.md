---
title: Variables
icon: lucide/list
---

# Variables

- Every variable a model, driver or coupling reads or writes, with its declared unit and frequency.
- Nothing produces it: load it from a file.
- *internal*: produced and consumed within one model.
- A weekly or monthly variable nothing produces, such as `temperature_weekly`, is usually made from the daily one by a `[[resample]]`; see [Combining models](../guides/combining-models.md#resampling).

--8<-- "docs_tools/_generated/variables.md"
