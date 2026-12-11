from collections import OrderedDict
from collections.abc import Callable
from typing import Any, Generic, NamedTuple, TypeVar, cast

from reactivex import GroupedObservable, Observable, abc
from reactivex import operators as ops
from reactivex.disposable import (
    CompositeDisposable,
    RefCountDisposable,
    SingleAssignmentDisposable,
)
from reactivex.internal.basic import identity
from reactivex.subject import Subject
from reactivex.typing import Mapper

_T = TypeVar("_T")
_TKey = TypeVar("_TKey")
_TValue = TypeVar("_TValue")


class _Mappers(NamedTuple, Generic[_T, _TKey, _TValue]):
    """The user-supplied mappers driving a group_by_until subscription."""

    key: Mapper[_T, _TKey]
    element: Mapper[_T, _TValue]
    duration: Callable[[GroupedObservable[_TKey, _TValue]], Observable[Any]]
    subject: Callable[[], Subject[_TValue]]


class _GroupByUntil(Generic[_T, _TKey, _TValue]):
    """Per-subscription state and handlers for group_by_until."""

    def __init__(
        self,
        observer: abc.ObserverBase[GroupedObservable[_TKey, _TValue]],
        scheduler: abc.SchedulerBase | None,
        mappers: _Mappers[_T, _TKey, _TValue],
    ) -> None:
        self.observer = observer
        self.scheduler = scheduler
        self.mappers = mappers
        # Snapshot writers when notifying: terminal handlers can expire groups.
        self.writers: OrderedDict[_TKey, Subject[_TValue]] = OrderedDict()
        self.group_disposable = CompositeDisposable()
        self.ref_count_disposable = RefCountDisposable(self.group_disposable)

    def on_error(self, error: Exception) -> None:
        for wrt in list(self.writers.values()):
            wrt.on_error(error)

        self.observer.on_error(error)

    def on_completed(self) -> None:
        for wrt in list(self.writers.values()):
            wrt.on_completed()

        self.observer.on_completed()

    def _open_group(self, key: _TKey, writer: Subject[_TValue]) -> bool:
        """Announce a new group; return False if the duration mapper failed."""
        group: GroupedObservable[_TKey, _TValue] = GroupedObservable(
            key, writer, self.ref_count_disposable
        )
        duration_group: GroupedObservable[_TKey, Any] = GroupedObservable(key, writer)
        try:
            duration = self.mappers.duration(duration_group)
        except Exception as e:
            self.on_error(e)
            return False

        self.observer.on_next(group)
        sad = SingleAssignmentDisposable()
        self.group_disposable.add(sad)

        def expire() -> None:
            if self.writers[key]:
                del self.writers[key]
                writer.on_completed()

            self.group_disposable.remove(sad)

        def on_next(value: Any) -> None:
            pass

        sad.disposable = duration.pipe(
            ops.take(1),
        ).subscribe(on_next, self.on_error, expire, scheduler=self.scheduler)
        return True

    def on_next(self, x: _T) -> None:
        try:
            key = self.mappers.key(x)
        except Exception as e:
            self.on_error(e)
            return

        writer = self.writers.get(key)
        if not writer:
            try:
                writer = self.mappers.subject()
            except Exception as e:
                self.on_error(e)
                return

            self.writers[key] = writer
            if not self._open_group(key, writer):
                return

        try:
            element = self.mappers.element(x)
        except Exception as error:
            self.on_error(error)
            return

        writer.on_next(element)


def group_by_until_(
    key_mapper: Mapper[_T, _TKey],
    element_mapper: Mapper[_T, _TValue] | None,
    duration_mapper: Callable[[GroupedObservable[_TKey, _TValue]], Observable[Any]],
    subject_mapper: Callable[[], Subject[_TValue]] | None = None,
) -> Callable[[Observable[_T]], Observable[GroupedObservable[_TKey, _TValue]]]:
    """Groups the elements of an observable sequence according to a
    specified key mapper function. A duration mapper function is used
    to control the lifetime of groups. When a group expires, it receives
    an OnCompleted notification. When a new element with the same key
    value as a reclaimed group occurs, the group will be reborn with a
    new lifetime request.

    Examples:
        >>> group_by_until(lambda x: x.id, None, lambda : reactivex.never())
        >>> group_by_until(
        ...     lambda x: x.id, lambda x: x.name, lambda grp: reactivex.never()
        ... )
        >>> group_by_until(
        ...     lambda x: x.id,
        ...     lambda x: x.name,
        ...     lambda grp: reactivex.never(),
        ...     lambda: ReplaySubject()
        ... )

    Args:
        key_mapper: A function to extract the key for each element.
        element_mapper: [Optional] A function to map each source element to
            the element emitted in the group. If None, elements are forwarded
            as-is.
        duration_mapper: A function to signal the expiration of a group.
        subject_mapper: A function that returns a subject used to initiate
            a grouped observable. Default mapper returns a Subject object.

    Returns: a sequence of observable groups, each of which corresponds to
    a unique key value, containing all elements that share that same key
    value. If a group's lifetime expires, a new group with the same key
    value can be created once an element with such a key value is
    encountered.
    """

    element_mapper_ = element_mapper or cast(Mapper[_T, _TValue], identity)

    def default_subject_mapper() -> Subject[_TValue]:
        return Subject()

    subject_mapper_ = subject_mapper or default_subject_mapper

    def group_by_until(
        source: Observable[_T],
    ) -> Observable[GroupedObservable[_TKey, _TValue]]:
        def subscribe(
            observer: abc.ObserverBase[GroupedObservable[_TKey, _TValue]],
            scheduler: abc.SchedulerBase | None = None,
        ) -> abc.DisposableBase:
            state: _GroupByUntil[_T, _TKey, _TValue] = _GroupByUntil(
                observer,
                scheduler,
                _Mappers[_T, _TKey, _TValue](
                    key_mapper, element_mapper_, duration_mapper, subject_mapper_
                ),
            )
            state.group_disposable.add(
                source.subscribe(
                    state.on_next,
                    state.on_error,
                    state.on_completed,
                    scheduler=scheduler,
                )
            )
            return state.ref_count_disposable

        return Observable(subscribe)

    return group_by_until


__all__ = ["group_by_until_"]
