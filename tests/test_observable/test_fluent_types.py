"""Static checks that the fluent API preserves element types.

The assertions are verified by the type checker (``just typecheck``); at
runtime they only make sure the chains execute.
"""

from types import MappingProxyType
from typing import assert_type

import reactivex as rx
from reactivex import Observable
from reactivex import operators as ops
from reactivex.notification import Notification
from reactivex.observable import GroupedObservable
from reactivex.operators._timeinterval import TimeInterval
from reactivex.operators._timestamp import Timestamp


def test_filtering_preserves_element_type() -> None:
    xs: Observable[int] = rx.of(1, 2, 3)
    assert_type(xs.filter(lambda x: x > 1), Observable[int])
    assert_type(xs.take(2).skip(1).first().last(), Observable[int])
    assert_type(xs.distinct().distinct_until_changed(), Observable[int])
    assert_type(xs.take_while(lambda x: x < 3), Observable[int])
    assert_type(xs.take_until(rx.never()), Observable[int])


def test_wrapping_operators() -> None:
    xs: Observable[int] = rx.of(1, 2, 3)
    assert_type(xs.materialize(), Observable[Notification[int]])
    assert_type(xs.materialize().dematerialize(), Observable[int])
    assert_type(xs.timestamp(), Observable[Timestamp[int]])
    assert_type(xs.time_interval(), Observable[TimeInterval[int]])


def test_flattening_operators() -> None:
    xss: Observable[Observable[int]] = rx.of(rx.of(1), rx.of(2))
    assert_type(xss.concat_all(), Observable[int])
    assert_type(xss.merge_all(), Observable[int])
    assert_type(xss.switch_latest(), Observable[int])


def test_pluck_and_group_by() -> None:
    ds: Observable[dict[str, int]] = rx.of({"a": 1})
    assert_type(ds.pluck("a"), Observable[int])
    ms: Observable[MappingProxyType[str, int]] = rx.of(MappingProxyType({"a": 1}))
    assert_type(ms.pluck("a"), Observable[int])
    assert_type(ms.pipe(ops.pluck("a")), Observable[int])
    xs: Observable[int] = rx.of(1, 2, 3)
    assert_type(xs.group_by(lambda x: str(x)), Observable[GroupedObservable[str, int]])


def test_start_with_widens() -> None:
    xs: Observable[int] = rx.of(1, 2, 3)
    result: list[int] = []
    xs.start_with(0).subscribe(result.append)
    assert result == [0, 1, 2, 3]

    assert_type(xs.start_with("a"), Observable[int | str])
