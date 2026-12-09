"""Alternatives are read off the modules, for the tests and the docs tooling."""

from viresco.registry import MODELS, registered
from viresco.testing._alternatives import alternatives, together

MODEL_NAMES = sorted(registered(MODELS))


def test_bucket_and_splash_are_alternatives():
    assert frozenset(("bucket", "splash")) in alternatives(MODEL_NAMES)


def test_every_model_is_in_a_group_with_no_alternatives():
    groups = together(MODEL_NAMES)
    clashes = alternatives(MODEL_NAMES)
    assert {model for group in groups for model in group} == set(MODEL_NAMES)
    for group in groups:
        assert not any(pair <= set(group) for pair in clashes), group
