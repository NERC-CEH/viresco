"""Which registered models cannot share a pipeline, for the tests and docs tooling.

Two models are alternatives when they define a node of the same name, as the
bucket and SPLASH both define `soil_moisture`: Hamilton refuses a graph with a
node defined twice, so a config loads one or the other. Nothing declares this;
it is read off the modules, and `tests/test_variables.py` already holds a shared
name to one unit and one frequency, so a shared name is the same quantity.
"""

import importlib
from collections.abc import Iterable
from itertools import combinations

from hamilton.graph import FunctionGraph

from viresco.registry import MODELS, registered


def defined_nodes(model: str) -> set[str]:
    """The nodes `model` defines with its default variants, not its inputs."""
    module = importlib.import_module(registered(MODELS)[model])
    graph = FunctionGraph.from_modules(module, config={})
    return {name for name, node in graph.nodes.items() if not node.user_defined}


def alternatives(models: Iterable[str]) -> set[frozenset[str]]:
    """The pairs among `models` that define a node of the same name."""
    nodes = {model: defined_nodes(model) for model in models}
    return {
        frozenset((a, b))
        for a, b in combinations(nodes, 2)
        if nodes[a] & nodes[b]
    }


def together(models: Iterable[str]) -> list[tuple[str, ...]]:
    """Groups of `models` that can share a pipeline, each model in at least one.

    Each group starts from one model and adds every other, in order, that is
    not an alternative to one already in it.
    """
    models = list(models)
    clashes = alternatives(models)
    groups: list[tuple[str, ...]] = []
    for first in models:
        group = [first]
        for other in models:
            if other not in group and all(
                frozenset((other, member)) not in clashes for member in group
            ):
                group.append(other)
        if sorted(group) not in [sorted(g) for g in groups]:
            groups.append(tuple(group))
    return groups
