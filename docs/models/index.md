---
title: Overview
icon: lucide/package
---

# Models

- A config enables a model with a section of its name, e.g. `[splash]`, holding its settings.
- Models that produce the same variable are alternatives: a pipeline uses one.
- Alternatives differ in the science; [drivers](drivers.md) differ only in the data they start from; [couplings](couplings.md) convert one model's output to another's input.
- [Variables](variables.md) lists every node any module reads or writes.
- [How the models connect](couplings.md#connections) draws the path between each pair of models where one feeds the other.

--8<-- "docs_tools/_generated/models.md"

## Time behaviour { #time-behaviour }

| Behaviour | Each step depends on | What it asks of you |
|-----------|---------|---------------------|
| Pointwise | That step's inputs alone | Nothing: results don't depend on the period run |
| Record | A window of steps, or the whole record; no state | Expect results to depend on the period run |
| Stateful | A state integrated from an initial condition | Choose a spin-up or an initial state |

- A stateful model's results depend on its spin-up and the first years of forcing: two runs over different periods disagree where they overlap, until the state forgets its start.
- Calibrating a stateful model against an observation that also drives the pipeline is not an independent test ([ADR 0002](../adr/0002-driven-pipelines.md)).

## Naming

- Daily and static nodes have bare names (`temperature`, `elevation`); weekly and monthly ones end in `_weekly` and `_monthly`.
- One name means one quantity, in one unit, at one frequency, across every module.
- See [Running on your own data](../guides/own-data.md#match-the-names) for loading data under these names.
