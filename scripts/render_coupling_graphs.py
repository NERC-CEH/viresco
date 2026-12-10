"""Render how each pair of models connects, for the couplings page.

For every ordered pair of registered models, this builds the config
`viresco.testing.config_gen` writes for the two together, which selects the
couplings between them, and keeps the pair if a path leads from the first
model's node to the second's. Each kept pair is drawn as that path alone, with
no input or config tables: the models, the couplings and the nodes passed
between them, each linked to its API reference entry as on the model pages.

A coupling that only a non-default setting brings into play is drawn by giving
its pair those settings in `SETTINGS`. One that only a third model brings into
play is drawn by drawing the pair again with that model, from `VIA`.

Run through `just graph-couplings`, which writes one snippet,
`docs_tools/_generated/coupling_graphs.md`, for
`models/couplings.md` to include.
It is not committed. Needs the Graphviz `dot` binary.
"""

import argparse
import tomllib
from itertools import permutations
from pathlib import Path
from typing import Any

import graphviz
import tomli_w
from catena.build import build_driver_from_config
from catena.config import Config
from catena.graph import GraphStyle
from catena.pipeline import prepare_config
from dotdoc import graph_html
from render_catalogue import _title
from render_model_graph import PATHS, link

from viresco.registry import MODELS, registered
from viresco.testing._alternatives import alternatives, defined_nodes
from viresco.testing.config_gen import generate_config

SETTINGS: dict[tuple[str, str], dict[str, dict[str, Any]]] = {
    ("splash", "pmodel"): {
        "pmodel": {"method_kphio": "sandoval"},
        "couplings": {"aridity_index_from": "splash", "ppfd_from": "splash"},
    },
}
"""Settings merged into a pair's generated config, by section, for a coupling
the defaults leave out. SPLASH's aridity index feeds only the P-model's
`sandoval` quantum yield, and `ppfd_from` is never selected on its own.
"""

VIA: dict[tuple[str, str], str] = {
    ("splash", "sgam"): "pedotransfer",
    ("bucket", "sgam"): "pedotransfer",
}
"""A third model each pair is drawn with a second time. With pedotransfer loaded,
a store reaches SGAM's water content through `relative_available_water` and the
soil's own water contents instead of a porosity.
"""

Key = tuple[str, str] | tuple[str, str, str]
"""A drawn graph: a pair of models, and the model it passes through if any."""


def _config(source: str, target: str, *via: str) -> Config:
    """The generated config for two models, any `via`, and the pair's `SETTINGS`."""
    config = generate_config(
        builtin_models=[source, *via, target], custom_modules=[], paths=PATHS
    )
    sections = tomllib.loads(config.dumps())
    for section, settings in SETTINGS.get((source, target), {}).items():
        sections.setdefault(section, {}).update(settings)
    return Config.loads(tomli_w.dumps(sections))


def _anchor(model: str, dr: Any) -> str:
    """The node a model's paths are drawn to and from.

    The node named after the model where there is one (`splash`, `acm`);
    otherwise the model's one node that none of its other nodes consumes, as
    `reference_evapotranspiration` is for `penman_monteith`.
    """
    own = defined_nodes(model)
    if model in own:
        return model
    nodes = dr.graph.nodes
    ends = [
        name
        for name in own
        if not any(d.name in own for d in nodes[name].depended_on_by)
    ]
    if len(ends) != 1:
        raise ValueError(
            f"{model!r} has no node named after it and {len(ends)} output nodes "
            f"({sorted(ends)}); name one after the model, or extend _anchor"
        )
    return ends[0]


def digraph(source: str, target: str, *via: str) -> graphviz.Digraph | None:
    """Draw the path from `source` to `target`, or `None` if there is none."""
    parsed, _ = prepare_config(_config(source, target, *via).parse())
    dr = build_driver_from_config(parsed)
    upstream, downstream = _anchor(source, dr), _anchor(target, dr)
    if not dr.what_is_the_path_between(upstream, downstream):
        return None
    style = GraphStyle.from_driver(dr, link=link)
    return style.apply(
        dr.visualize_path_between(
            upstream,
            downstream,
            strict_path_visualization=True,
            hide_inputs=True,
            **style.hamilton_kwargs(),
        )
    )


def pairs() -> dict[Key, graphviz.Digraph]:
    """Every ordered pair of registered models with a path between, drawn.

    Alternatives, which define the same node, cannot share a pipeline, so
    they are never a pair. A pair in `VIA` follows, drawn again with its model.
    """
    models = registered(MODELS)
    clashes = alternatives(models)
    drawn: dict[Key, graphviz.Digraph | None] = {}
    for pair in permutations(models, 2):
        if frozenset(pair) in clashes:
            continue
        drawn[pair] = digraph(*pair)
        if pair in VIA:
            drawn[(*pair, VIA[pair])] = digraph(*pair, VIA[pair])
    return {key: graph for key, graph in drawn.items() if graph is not None}


def _settings_note(pair: tuple[str, str]) -> str:
    settings = [
        f"`{key} = {tomli_w.dumps({'v': value})[4:].strip()}`"
        for section in SETTINGS.get(pair, {}).values()
        for key, value in section.items()
    ]
    return f"Drawn with {', '.join(settings)}.\n\n" if settings else ""


def render() -> str:
    """The snippet: a heading, any settings, and the graph for each pair."""
    blocks = []
    for (source, target, *via), graph in pairs().items():
        through = "".join(f", through {_title(v, short=True)}" for v in via)
        heading = (
            f"### {_title(source, short=True)} → {_title(target, short=True)}"
            f"{through} {{ #{'--'.join([source, target, *via])} }}"
        )
        html = graph_html(graph, controls=True, dark="auto")
        note = "" if via else _settings_note((source, target))
        blocks.append(f"{heading}\n\n{note}{html}\n")
    return "\n".join(blocks)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Destination .md path.")
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render())
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
