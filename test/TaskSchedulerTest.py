import asyncio
import pytest

from utils.TaskScheduler import TaskScheduler


class TestSchedulerTest:

    @pytest.fixture(autouse=True)
    async def clean_scheduler_tasks(self):
        TaskScheduler._tasks.clear()
        yield
        for task in list(TaskScheduler._tasks):
            if not task.done():
                task.cancel()
        TaskScheduler._tasks.clear()

    @pytest.mark.asyncio
    async def test_schedule_task_tracks_and_discards_on_completion(self):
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
    async def test_schedule_task_discards_on_execution(self):
        async def failing_worker():
            await asyncio.sleep(0)
            raise RuntimeError("Error")

        task = TaskScheduler.schedule_task(failing_worker())
        assert task in TaskScheduler._tasks

        with pytest.raises(RuntimeError, match="Error"):
            await task
        await asyncio.sleep(0)

        assert task not in TaskScheduler._tasks

    @pytest.mark.asyncio
    async def test_schedule_task_cancels_running_task_and_starts_new_one(self):
        started = asyncio.Event()
        cancelled = False

        async def worker():
            nonlocal cancelled
            started.set()
            try:
                await asyncio.sleep(10)
            except asyncio.CancelledError:
                cancelled = True
                raise

        async def new_worker():
            return "replacement"

        task = asyncio.create_task(worker())
        await started.wait()

        new_task = TaskScheduler.reschedule_task(task, new_worker)
        result = await new_task

        with pytest.raises(asyncio.CancelledError):
            await task

        assert cancelled is True
        assert task.cancelled()
        assert result == "replacement"

    @pytest.mark.asyncio
    async def test_reschedule_task_does_not_cancel_already_done_task(self):
        factory_called = False
        async def already_finished() -> str:
            return "old"

        async def replacement() -> str:
            nonlocal factory_called
            factory_called = True
            return "new"

        old_task = asyncio.create_task(already_finished())
        await old_task
        assert old_task.done()

        new_task = TaskScheduler.reschedule_task(old_task, replacement)
        result = await new_task

        assert factory_called is True
        assert not old_task.cancelled()
        assert result == "new"
