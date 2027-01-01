from collections.abc import Callable
from sys import maxsize
from typing import TypeVar

from reactivex import Observable, abc, defer
from reactivex import operators as ops
from reactivex.internal import curry_flip

_T = TypeVar("_T")


@curry_flip
def slice_(
    source: Observable[_T],
    start: int | None = None,
    stop: int | None = None,
    step: int | None = None,
) -> Observable[_T]:
    """Slices the given observable.

    It is basically a wrapper around the operators
    :func:`skip <reactivex.operators.skip>`,
    :func:`skip_last <reactivex.operators.skip_last>`,
    :func:`take <reactivex.operators.take>`,
    :func:`take_last <reactivex.operators.take_last>` and
    :func:`filter <reactivex.operators.filter>`.

    The following diagram helps you remember how slices works with streams.

    Positive numbers are relative to the start of the events, while negative
    numbers are relative to the end (close) of the stream.

    .. code::

        r---e---a---c---t---i---v---e---!
        0   1   2   3   4   5   6   7   8
       -8  -7  -6  -5  -4  -3  -2  -1   0

    Examples:
        >>> result = source.pipe(slice(1, 10))
        >>> result = slice(1, 10)(source)
        >>> result = source.pipe(slice(1, -2))
        >>> result = source.pipe(slice(1, -1, 2))

    Args:
        source: Observable to slice
        start: Start index
        stop: Stop index
        step: Step size

    Returns:
        A sliced observable sequence.
    """
    _start: int = 0 if start is None else start
    _stop: int = maxsize if stop is None else stop
    _step: int = 1 if step is None else step

    if _step == 0:
        raise ValueError("slice step cannot be zero")

    if _step < 0:
        # Reversing events is not supported
        raise TypeError("Negative step not supported.")

    if _start < 0 and stop is not None and _stop > 0:
        return _slice_mixed_bounds(source, slice(_start, _stop, _step))

    return _slice_simple(source, slice(_start, _stop, _step))


def _every_nth(step: int) -> Callable[[Observable[_T]], Observable[_T]]:
    """Keep every step-th element, counting from the first."""

    def on_step(_: _T, index: int) -> bool:
        return index % step == 0

    return ops.filter_indexed(on_step)


def _slice_simple(source: Observable[_T], bounds: slice) -> Observable[_T]:
    """Slice a source whose bounds are not of mixed sign."""
    start: int = bounds.start
    stop: int = bounds.stop
    step: int = bounds.step
    result = source

    if stop >= 0:
        result = result.pipe(ops.take(stop))

    if start > 0:
        result = result.pipe(ops.skip(start))
    elif start < 0:
        result = result.pipe(ops.take_last(-start))

    if stop < 0:
        result = result.pipe(ops.skip_last(-stop))

    if step > 1:
        result = result.pipe(_every_nth(step))

    return result


def _slice_mixed_bounds(source: Observable[_T], bounds: slice) -> Observable[_T]:
    start: int = bounds.start
    stop: int = bounds.stop
    step: int = bounds.step

    def factory(_: abc.SchedulerBase) -> Observable[_T]:
        def before_stop(item: tuple[_T, int]) -> bool:
            return item[1] < stop

        def with_index(value: _T, index: int) -> tuple[_T, int]:
            return (value, index)

        def discard_index(item: tuple[_T, int]) -> _T:
            return item[0]

        # Keep source indices until the tail is known. Taking the positive
        # stop first would make the negative start relative to that prefix.
        tail = source.pipe(
            ops.map_indexed(with_index),
            ops.take_last(-start),
            ops.take_while(before_stop),
            ops.map(discard_index),
        )
        if step > 1:
            return tail.pipe(_every_nth(step))
        return tail

    # The generated indices must restart for each subscription.
    return defer(factory)


__all__ = ["slice_"]
