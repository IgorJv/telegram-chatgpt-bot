import asyncio
from collections.abc import Coroutine
from typing import Any

class TaskScheduler:
    _tasks: set[asyncio.Task[Any]] = set()

    @staticmethod
    def schedule_task(coro: Coroutine[Any, Any, Any]) -> asyncio.Task[Any]:
        task = asyncio.create_task(coro)
        TaskScheduler._tasks.add(task)
        task.add_done_callback(TaskScheduler._tasks.discard)
        return task
