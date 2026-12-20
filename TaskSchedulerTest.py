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

@pytest.mark.asyncio
async def test_schedule_task_tracks_and_discards_on_completion():
    gate = asyncio.Event()

    async def worker():
        await gate.wait()
        return "done"

    task = TaskScheduler.schedule_task(worker())

    assert task in TaskScheduler._tasks
    assert not task.done()

    gate.set()
    result = await task
    await asyncio.sleep(0) # allow done_callback to run

    assert result == "done"
    assert task not in TaskScheduler._tasks

@pytest.mark.asyncio
async def test_schedule_task_discards_on_execution():
    async def failing_worker():
        await asyncio.sleep(0)
        raise RuntimeError("Error")

    task = TaskScheduler.schedule_task(failing_worker())
    assert task in TaskScheduler._tasks

    with pytest.raises(RuntimeError, match="Error"):
        await task
    await asyncio.sleep(0)

    assert task not in TaskScheduler._tasks