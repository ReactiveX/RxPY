"""Static checks that the fluent API preserves element types.

The assertions are verified by the type checker (``just typecheck``); at
runtime they only make sure the chains execute.
"""

from types import MappingProxyType
from typing import Any, assert_type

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


def test_combining_operators() -> None:
    xs: Observable[int] = rx.of(1)
    ys: Observable[str] = rx.of("a")
    zs: Observable[bool] = rx.of(True)

    assert_type(xs.zip(ys), Observable[tuple[int, str]])
    assert_type(xs.zip(ys, zs), Observable[tuple[int, str, bool]])
    assert_type(xs.combine_latest(ys), Observable[tuple[int, str]])
    assert_type(xs.with_latest_from(ys, zs), Observable[tuple[int, str, bool]])

    assert_type(xs.pipe(ops.zip(ys)), Observable[tuple[int, str]])
    assert_type(xs.pipe(ops.combine_latest(ys, zs)), Observable[tuple[int, str, bool]])
    assert_type(xs.pipe(ops.with_latest_from(ys)), Observable[tuple[int, str]])

    assert_type(rx.zip(xs, ys), Observable[tuple[int, str]])
    assert_type(rx.with_latest_from(xs, ys), Observable[tuple[int, str]])

    assert_type(xs.zip(ys, ys, ys, ys), Observable[tuple[Any, ...]])

    result: list[tuple[int, str]] = []
    xs.zip(ys).subscribe(result.append)
    assert result == [(1, "a")]


def test_fork_join_and_zip_latest() -> None:
    xs: Observable[int] = rx.of(1)
    ys: Observable[str] = rx.of("a")
    zs: Observable[bool] = rx.of(True)

    assert_type(xs.fork_join(ys), Observable[tuple[int, str]])
    assert_type(xs.fork_join(ys, zs), Observable[tuple[int, str, bool]])
    assert_type(xs.zip_latest(ys), Observable[tuple[int, str]])

    assert_type(xs.pipe(ops.fork_join(ys)), Observable[tuple[int, str]])
    assert_type(xs.pipe(ops.zip_latest(ys, zs)), Observable[tuple[int, str, bool]])

    assert_type(rx.fork_join(xs, ys), Observable[tuple[int, str]])
    assert_type(rx.zip_latest(xs, ys), Observable[tuple[int, str]])

    assert_type(xs.fork_join(ys, ys, ys, ys), Observable[tuple[Any, ...]])
    assert_type(xs.zip_latest(ys, ys, ys, ys), Observable[tuple[Any, ...]])

    result: list[tuple[int, str]] = []
    xs.fork_join(ys).subscribe(result.append)
    assert result == [(1, "a")]


def repeat(n: int, s: str) -> str:
    return s * n


def to_str(x: int) -> str:
    return str(x)


def test_starmap_last_or_default_group_by_until() -> None:
    pairs: Observable[tuple[int, str]] = rx.of((1, "a"))
    assert_type(pairs.starmap(lambda n, s: s * n), Observable[str])
    assert_type(pairs.pipe(ops.starmap(repeat)), Observable[str])

    xs: Observable[int] = rx.of(1, 2, 3)
    assert_type(xs.last_or_default(), Observable[int | None])
    assert_type(xs.last_or_default(0), Observable[int])
    assert_type(xs.last_or_default("none"), Observable[int | str])
    assert_type(xs.last_or_default(0, lambda x: x > 1), Observable[int])

    grouped = xs.group_by_until(lambda x: str(x), None, lambda g: rx.never())
    assert_type(grouped, Observable[GroupedObservable[str, int]])
    mapped = xs.group_by_until(lambda x: x % 2, lambda x: str(x), lambda g: rx.never())
    assert_type(mapped, Observable[GroupedObservable[int, str]])
    piped = xs.pipe(ops.group_by_until(to_str, None, lambda g: rx.never()))
    assert_type(piped, Observable[GroupedObservable[str, int]])

    result: list[int] = []
    xs.last_or_default(0).subscribe(result.append)
    assert result == [3]
