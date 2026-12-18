import asyncio
from collections.abc import Callable, Coroutine
from typing import Any
import pytest

from TaskScheduler import TaskScheduler


class TestSchedulerTest:

    @pytest.fixture(autouse=True)
    async def test_add_message(self):
        TaskScheduler._tasks.clear()
        yield
        for task in list(TaskScheduler._tasks):
            if not task.done():
                task.cancel()
        TaskScheduler._tasks.clear()

