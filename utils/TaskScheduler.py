from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
from typing import Any

class TaskScheduler:
    _tasks: set[asyncio.Task[Any]] = set()

    @staticmethod
    def schedule_task(coro: Coroutine[Any, Any, Any]) -> asyncio.Task[Any]:
        task = asyncio.create_task(coro)
        TaskScheduler._tasks.add(task)
        task.add_done_callback(TaskScheduler._tasks.discard)
        return task

    @staticmethod
    def reschedule_task(
            current_task: asyncio.Task[Any] | None,
            coro_factory: Callable[[],
            Coroutine[Any, Any, Any]]) -> asyncio.Task[Any]:
        if current_task is not None and not current_task.done():
            current_task.cancel()
        return asyncio.create_task(coro_factory())
