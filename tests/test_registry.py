"""Everything that lists viresco's modules agrees with the registry.

The `catena.modules` entry points are the one list of model, driver and
coupling modules
(see `viresco.registry`). The places that cannot read it, the package
`__all__` lists and the documentation, are checked against it here, so that
adding a module and forgetting one of them fails with a message naming it.
"""

import pkgutil
import re
import tomllib
from importlib import import_module
from pathlib import Path

import pytest

from viresco.registry import (
    COUPLINGS,
    DOMAINS,
    DRIVERS,
    MODELS,
    import_registered,
    registered,
)

ROOT = Path(__file__).parent.parent
DOCS = ROOT / "docs"

GENERATED_PER_MODULE = ("graphs/{name}.html", "guides/{name}.md", "reference/{name}.md")
"""What a model page includes from `docs_tools/_generated/`, rendered per module
by `scripts/`."""

_INCLUDE = re.compile(
    r'^--8<-- "docs_tools/_generated/(graphs|guides|reference)/([^/".]+)\.\w+"',
    re.MULTILINE,
)

PAGES = {
    MODELS: "models/{name}.md",
    DRIVERS: None,
}
"""For each package, the page each module has of its own, if any. The models
overview and the drivers page are generated (`scripts/render_catalogue.py`),
so they need no check.
"""


def _nav_pages() -> set[str]:
    """Every page in the zensical nav, however deeply nested."""

    def walk(entry) -> list[str]:
        if isinstance(entry, str):
            return [entry]
        if isinstance(entry, dict):
            return [page for value in entry.values() for page in walk(value)]
        return [page for item in entry for page in walk(item)]

    nav = tomllib.loads((ROOT / "zensical.toml").read_text())["project"]["nav"]
    return set(walk(nav))


def _cases() -> list[tuple[str, str]]:
    return [(package, name) for package in PAGES for name in registered(package)]


@pytest.mark.parametrize("package", PAGES)
def test_every_module_in_the_package_is_registered(package):
    """A module with no entry point is invisible to catena and to every check."""
    found = {
        info.name
        for info in pkgutil.iter_modules(import_module(package).__path__)
        if not info.name.startswith("_")
    }
    assert found == set(registered(package)), (
        f"modules in {package} without a `catena.modules` entry point in "
        f"pyproject.toml: {sorted(found - set(registered(package)))}; "
        "run `uv sync` after adding one"
    )


def test_module_names_are_unique_across_packages():
    """A module's name is its config section, so two packages cannot share one.

    `pyproject.toml` can hold only one entry point per name, so the second
    module would be unregistered; this says why before that test fails.
    """
    seen: dict[str, list[str]] = {}
    for package in PAGES:
        for info in pkgutil.iter_modules(import_module(package).__path__):
            if not info.name.startswith("_"):
                seen.setdefault(info.name, []).append(package)
    seen.setdefault(COUPLINGS.rpartition(".")[2], []).append(COUPLINGS)
    clashes = {name: where for name, where in seen.items() if len(where) > 1}
    assert not clashes, (
        "a module's name is its catena config section and must be unique across "
        f"models, drivers and couplings; these are not: {clashes}"
    )


@pytest.mark.parametrize("package", PAGES)
def test_package_all_matches_the_registry(package):
    assert sorted(import_module(package).__all__) == list(registered(package))


@pytest.mark.parametrize(("package", "name"), _cases())
def test_section_name_is_the_module_name(package, name):
    assert registered(package)[name] == f"{package}.{name}"


@pytest.mark.parametrize(
    ("package", "name"), [case for case in _cases() if PAGES[case[0]] is not None]
)
def test_module_has_a_docs_page_in_the_nav(package, name):
    page = PAGES[package].format(name=name)
    assert (DOCS / page).is_file(), f"docs/{page} is missing"
    assert page in _nav_pages(), f"{page} is not in the zensical.toml nav"


@pytest.mark.parametrize(
    ("package", "name"), [case for case in _cases() if PAGES[case[0]] is not None]
)
def test_module_page_includes_its_own_generated_content(package, name):
    """The graph, guides and Reference, each named for this module.

    A page copied from another, or left behind by a rename, otherwise shows
    the wrong model's DAG, or none, without failing the build.
    """
    page = PAGES[package].format(name=name)
    text = (DOCS / page).read_text()
    for include in GENERATED_PER_MODULE:
        snippet = f'--8<-- "docs_tools/_generated/{include.format(name=name)}"'
        assert snippet in text, f"docs/{page} does not include {snippet}"
    others = {f"{kind}/{module}" for kind, module in _INCLUDE.findall(text)} - {
        f"{kind}/{name}" for kind in ("graphs", "guides", "reference")
    }
    assert not others, f"docs/{page} includes another module's content: {others}"


def _models_nav() -> list:
    nav = tomllib.loads((ROOT / "zensical.toml").read_text())["project"]["nav"]
    return next(entry["Models"] for entry in nav if "Models" in entry)


@pytest.mark.parametrize(("name", "module"), import_registered(MODELS).items())
def test_model_declares_a_domain_and_sits_under_it_in_the_nav(name, module):
    """The Models nav groups pages by domain, so alternatives sit side by side."""
    domain = getattr(module, "DOMAIN", None)
    assert domain in DOMAINS, f"{name}.DOMAIN is {domain!r}, not one of {DOMAINS}"
    sections = {
        title: pages
        for entry in _models_nav()
        if isinstance(entry, dict)
        for title, pages in entry.items()
    }
    heading = domain.capitalize()
    assert heading in sections, f"the Models nav has no {heading!r} section"
    assert f"models/{name}.md" in sections[heading], (
        f"models/{name}.md is not under {heading!r} in the Models nav"
    )


def test_couplings_have_their_page():
    page = "models/couplings.md"
    assert (DOCS / page).is_file(), f"docs/{page} is missing"
    assert page in _nav_pages(), f"{page} is not in the zensical.toml nav"
    assert registered(COUPLINGS) == {"couplings": COUPLINGS}
