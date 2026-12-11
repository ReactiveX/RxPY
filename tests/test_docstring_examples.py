"""Run the ``>>>`` examples in the public docstrings.

The examples are usage snippets, not doctests: they show no output, and they use
names such as ``source`` and ``trigger`` that stand for "some observable" or
"some callback". This test executes each example and fails on an exception such
as a SyntaxError, a missing attribute or a call with the wrong arguments, so an
example cannot drift out of step with the API. Results are not compared.

Each docstring runs in its own namespace, with its examples in order, so later
examples can use names that earlier ones define. The namespace holds:

* the conventional placeholder names listed in ``PLACEHOLDERS``,
* the documented function itself under its own name (``parse(...)``),
* the bare names of ``reactivex.operators`` for docstrings of operators, and the
  bare names of ``reactivex`` for everything else (``take(5)``, ``timer(1.0)``).

An example that needs more than that should define what it uses.
"""

import doctest
import importlib
import inspect
import pkgutil
from datetime import datetime, timedelta
from pprint import pprint
from types import ModuleType
from typing import Any

import pytest

import reactivex as rx
from reactivex import Observer
from reactivex import operators as ops
from reactivex.notification import OnNext
from reactivex.scheduler import TimeoutScheduler
from reactivex.subject import AsyncSubject, ReplaySubject, Subject

# Docstrings that cannot run in a plain test process.
SKIPPED: dict[str, str] = {
    "reactivex.observable.mixins.utility.UtilityMixin.to_future": (
        "needs a running event loop"
    ),
    "reactivex.scheduler.mainloop.gtkscheduler.GtkScheduler.__init__": (
        "needs PyGObject (gi)"
    ),
}

# Packages that are not part of the documented public API.
PRIVATE_PACKAGES = ("reactivex.internal",)


def _noop(*args: Any, **kwargs: Any) -> None:
    return None


def _identity(value: Any) -> Any:
    return value


def _build_placeholders() -> dict[str, Any]:
    observables = [
        "source",
        "source1",
        "source2",
        "observable",
        "observable1",
        "observable2",
        "observable3",
        "obs",
        "obs0",
        "obs1",
        "obs2",
        "obs3",
        "xs",
        "ys",
        "zs",
        "other",
        "other1",
        "other2",
        "other_source",
        "other_observable",
        "trigger",
        "trigger_observable",
        "sample_observable",
        "fallback",
        "fallback_observable",
        "left",
        "right",
        "source_of_sources",
        "source_of_observables",
    ]
    names: dict[str, Any] = {name: rx.of(1, 2, 3) for name in observables}
    callbacks = ["f", "g", "h", "fn", "gn", "mapper", "send", "on_next", "on_error"]
    names.update(dict.fromkeys(callbacks, _identity))
    names.update(
        {
            "on_completed": _noop,
            "condition": lambda: True,
            "x": 1,
            "observer": Observer(),
            "notification": OnNext(1),
            "scheduler": TimeoutScheduler(),
            "log": type("Log", (), {"debug": staticmethod(_noop)})(),
            "pprint": pprint,
            "datetime": datetime,
            "timedelta": timedelta,
            "TimeoutScheduler": TimeoutScheduler,
            "Subject": Subject,
            "AsyncSubject": AsyncSubject,
            "ReplaySubject": ReplaySubject,
            "rx": rx,
            "reactivex": rx,
            "ops": ops,
            "operators": ops,
        }
    )
    return names


PLACEHOLDERS = _build_placeholders()


def _bare_names(module: Any) -> dict[str, Any]:
    return {name: getattr(module, name) for name in getattr(module, "__all__", [])}


def _is_private(module_name: str) -> bool:
    parts = module_name.split(".")
    return any(p.startswith("_") for p in parts[1:]) or any(
        module_name == pkg or module_name.startswith(pkg + ".")
        for pkg in PRIVATE_PACKAGES
    )


class Docstring:
    def __init__(self, name: str, doc: str, owner: Any, scope: str) -> None:
        self.name = name
        self.doc = doc
        self.owner = owner
        self.scope = scope


def _collect() -> list[Docstring]:
    found: list[Docstring] = []
    seen: set[int] = set()

    def add(name: str, obj: Any, scope: str, *, bind: bool) -> None:
        if id(obj) in seen:
            return
        seen.add(id(obj))
        doc = getattr(obj, "__doc__", None)
        if isinstance(doc, str) and ">>>" in doc:
            found.append(
                Docstring(name, inspect.cleandoc(doc), obj if bind else None, scope)
            )

    def visit_class(name: str, cls: type, scope: str) -> None:
        add(name, cls, scope, bind=False)
        for key, value in vars(cls).items():
            member = value.fget if isinstance(value, property) else value
            if inspect.isfunction(member):
                add(f"{name}.{key}", member, scope, bind=False)

    modules: list[ModuleType] = [rx]
    for info in pkgutil.walk_packages(rx.__path__, "reactivex."):
        if not _is_private(info.name):
            modules.append(importlib.import_module(info.name))

    for module in modules:
        scope = "operators" if module.__name__ == "reactivex.operators" else "reactivex"
        add(module.__name__, module, scope, bind=False)
        for key, value in vars(module).items():
            if getattr(value, "__module__", None) != module.__name__:
                continue
            if inspect.isfunction(value):
                add(f"{module.__name__}.{key}", value, scope, bind=True)
            elif inspect.isclass(value):
                visit_class(f"{module.__name__}.{key}", value, scope)
    return found


DOCSTRINGS = _collect()


def _namespace(item: Docstring) -> dict[str, Any]:
    names = _bare_names(ops if item.scope == "operators" else rx)
    names.update(PLACEHOLDERS)
    if item.owner is not None:
        names[item.owner.__name__] = item.owner
    return names


def test_docstrings_were_found() -> None:
    examples = sum(
        len(doctest.DocTestParser().get_examples(item.doc)) for item in DOCSTRINGS
    )
    assert len(DOCSTRINGS) > 250
    assert examples > 700


def test_skipped_docstrings_exist() -> None:
    assert set(SKIPPED) <= {item.name for item in DOCSTRINGS}


@pytest.mark.parametrize("item", DOCSTRINGS, ids=lambda item: item.name)
def test_docstring_examples_run(item: Docstring) -> None:
    if item.name in SKIPPED:
        pytest.skip(SKIPPED[item.name])

    namespace = _namespace(item)

    for example in doctest.DocTestParser().get_examples(item.doc):
        try:
            # A name in angle brackets is not a file, so coverage ignores it.
            filename = f"<docstring {item.name}>"
            exec(compile(example.source, filename, "exec"), namespace)
        except Exception as error:
            pytest.fail(
                f"{item.name}: example failed with {type(error).__name__}: {error}\n"
                f"    >>> {example.source.strip()}\n"
                "Fix the example, or define what it uses in the example itself. "
                "Conventional placeholder names are listed in PLACEHOLDERS.",
                pytrace=False,
            )
