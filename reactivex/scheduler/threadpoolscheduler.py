from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any

from reactivex import abc, typing

from .newthreadscheduler import NewThreadScheduler


class ThreadPoolScheduler(NewThreadScheduler):
    """A scheduler that schedules work via the thread pool."""

    class ThreadPoolThread(abc.StartableBase):
        """Wraps a concurrent future as a thread."""

        def __init__(
            self, executor: ThreadPoolExecutor, target: typing.StartableTarget
        ) -> None:
            self.executor: ThreadPoolExecutor = executor
            self.target: typing.StartableTarget = target
            self.future: Future[Any] | None = None

        def start(self) -> None:
            self.future = self.executor.submit(self.target)

        def cancel(self) -> None:
            if self.future:
                self.future.cancel()

    def __init__(self, max_workers: int | None = None) -> None:
        self.executor: ThreadPoolExecutor = ThreadPoolExecutor(max_workers=max_workers)

        def thread_factory(
            target: typing.StartableTarget,
        ) -> ThreadPoolScheduler.ThreadPoolThread:
            return self.ThreadPoolThread(self.executor, target)

        super().__init__(thread_factory)
