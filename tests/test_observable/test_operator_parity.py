"""Keep the operator functions and the fluent Observable methods in step.

Every operator exists twice: as a function in ``reactivex.operators`` and as a
method on ``Observable``. The type checker verifies that the method calls the
operator correctly, but it cannot see that the two present the same interface to
callers. These tests compare names, parameter kinds and defaults.

Known differences are listed with a reason. A listed difference that no longer
exists fails the test, so the lists only ever shrink.
"""

import inspect
from typing import Any

import pytest

import reactivex.operators as ops
from reactivex import Observable

# Operators without a fluent method of the same name.
NO_FLUENT_METHOD: dict[str, str] = {
    "tap": "alias of do_action; the fluent method is called do",
    "zip_with_list": "alias of zip_with_iterable",
}

# Operators whose fluent method differs from the operator on purpose or by history.
KNOWN_DIFFERENCES: dict[str, str] = {
    "do": "the operator takes an observer; the method takes callbacks (see tap)",
    "filter_indexed": "the operator accepts None; the method requires a predicate",
    "map": "the operator accepts None (identity); the method requires a mapper",
    "multicast": "the method does not expose subject_factory and mapper",
    "pluck_attr": "the parameter is named prop on the operator and attr on the method",
    "skip_while_indexed": "the parameter is named predicate on the operator and "
    "predicate_indexed on the method",
    "starmap_indexed": "the parameter is named mapper on the operator and "
    "mapper_indexed on the method",
    "switch_map": "the operator accepts None; the method requires a project function",
    "switch_map_indexed": "the parameter is named project on the operator and "
    "mapper_indexed on the method",
    "take_while_indexed": "the parameter is named predicate on the operator and "
    "predicate_indexed on the method",
}

# The names of *args are not part of the call interface.
_VARIADIC = (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)


def _interface(function: Any, *, skip_self: bool = False) -> list[tuple[str, Any, Any]]:
    parameters = list(inspect.signature(function).parameters.values())
    if skip_self:
        parameters = parameters[1:]
    return [
        (
            "*" if p.kind in _VARIADIC else p.name,
            p.kind,
            "<required>" if p.default is inspect.Parameter.empty else p.default,
        )
        for p in parameters
    ]


def _operators() -> list[str]:
    return [name for name in ops.__all__ if callable(getattr(ops, name))]


def test_operator_list_is_not_empty() -> None:
    assert len(_operators()) > 100


@pytest.mark.parametrize("name", _operators())
def test_operator_has_fluent_method(name: str) -> None:
    if name in NO_FLUENT_METHOD:
        assert not hasattr(Observable, name), (
            f"Observable.{name} now exists; remove it from NO_FLUENT_METHOD"
        )
        return

    assert hasattr(Observable, name), (
        f"operators.{name} has no Observable.{name} method. Add one, or list "
        "the operator in NO_FLUENT_METHOD with a reason."
    )


@pytest.mark.parametrize("name", [n for n in _operators() if n not in NO_FLUENT_METHOD])
def test_fluent_method_matches_operator(name: str) -> None:
    operator = _interface(getattr(ops, name))
    method = _interface(getattr(Observable, name), skip_self=True)

    if name in KNOWN_DIFFERENCES:
        assert operator != method, (
            f"Observable.{name} now matches operators.{name}; remove it from "
            "KNOWN_DIFFERENCES"
        )
        return

    assert operator == method, (
        f"Observable.{name} and operators.{name} differ.\n"
        f"  operator: {operator}\n  method:   {method}\n"
        "Make them match, or list the operator in KNOWN_DIFFERENCES with a reason."
    )


def test_exception_lists_only_name_real_operators() -> None:
    operators = set(_operators())
    assert set(NO_FLUENT_METHOD) <= operators
    assert set(KNOWN_DIFFERENCES) <= operators
    assert not set(NO_FLUENT_METHOD) & set(KNOWN_DIFFERENCES)
