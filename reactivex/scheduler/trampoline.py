from collections import deque
from threading import Condition, Lock

from reactivex.internal.priorityqueue import PriorityQueue

from .scheduleditem import ScheduledItem


class Trampoline:
    def __init__(self) -> None:
        self._idle: bool = True
        self._queue: PriorityQueue[ScheduledItem] = PriorityQueue()
        self._lock: Lock = Lock()
        self._condition: Condition = Condition(self._lock)

    def idle(self) -> bool:
        with self._lock:
            return self._idle

    def run(self, item: ScheduledItem) -> None:
        with self._lock:
            self._queue.enqueue(item)
            if self._idle:
                self._idle = False
            else:
                self._condition.notify()
                return
        try:
            self._run()
        finally:
            with self._lock:
                self._idle = True
                self._queue.clear()

    def _run(self) -> None:
        ready: deque[ScheduledItem] = deque()
        while True:
            with self._lock:
                self._gather_ready(ready)

            self._invoke_ready(ready)

            with self._lock:
                if self._wait_for_next_item():
                    break

    def _gather_ready(self, ready: deque[ScheduledItem]) -> None:
        """Move due items to ready. Called under the lock."""
        while len(self._queue) > 0:
            item: ScheduledItem = self._queue.peek()
            if item.duetime > item.scheduler.now:
                break
            self._queue.dequeue()
            ready.append(item)

    @staticmethod
    def _invoke_ready(ready: deque[ScheduledItem]) -> None:
        while len(ready) > 0:
            item = ready.popleft()
            if not item.is_cancelled():
                item.invoke()

    def _wait_for_next_item(self) -> bool:
        """Wait until the next item is due. Called under the lock. Returns
        True if the queue is empty and the run loop is done."""
        if len(self._queue) == 0:
            return True
        item: ScheduledItem = self._queue.peek()
        seconds = (item.duetime - item.scheduler.now).total_seconds()
        if seconds > 0.0:
            self._condition.wait(seconds)
        return False


__all__ = ["Trampoline"]
