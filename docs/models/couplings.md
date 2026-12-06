---
title: Couplings
icon: lucide/cable
---

# Couplings

<!-- stub: why models need converting between, e.g. P-model GPP in µg m-2 s-1 against the g m-2 d-1 SGAM reads. -->

- A coupling turns one model's output into another model's input.
- Each is selected by a key named for the node it produces, in `[couplings]`; nothing is on until a key is set.
- `catena init` sets none of these keys.
- A coupling runs at its source's frequency; a coarser consumer reads it through a `[[resample]]`.
- Physical constants in a coupling are settings, under `[couplings]`.
- Leave `ppfd_from` unset where radiation is measured: SPLASH's PPFD comes from sunshine fraction.
- [Combining models](../guides/combining-models.md) says how to join models in a config.

--8<-- "docs_tools/_generated/couplings.md"

## How the models connect { #connections }

- One graph per pair of models where one feeds the other, drawn from the config viresco writes for the two.
- Each shows only the path between them; the model pages list everything else.
- A coupling selected only by a non-default setting is drawn with that setting, named under its graph.

--8<-- "docs_tools/_generated/coupling_graphs.md"

## The couplings

--8<-- "docs_tools/_generated/coupling_nodes.md"
