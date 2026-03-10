"""A trick for keeping track of background tasks in FastAPI. Utilized in
order to keep the server running while the tasks are being executed."""

from collections.abc import Callable
from threading import Thread

from fastapi import BackgroundTasks as OriginalBackgroundTasks


class BackgroundTasks(OriginalBackgroundTasks):
    def __init__(self):
        super().__init__()
        self.tasks = []

    def add_task(self, func: Callable, *args, **kwargs) -> None:
        """
        Receives a function, generates a task for it and adds it to the
        tasks list.
        @param func: A function to execute in "the background".
        @param args: Additional args to pass to the Thread created for the
        function.
        @param kwargs: Additional kwargs to pass to the Thread created for
        the function.
        """

        # Wrapper function to clean up the task after it completes
        def wrapped_func(*args, **kwargs):
            try:
                func(*args, **kwargs)
            finally:
                self.tasks.remove(thread)

        thread = Thread(target=wrapped_func, args=args, kwargs=kwargs)
        self.tasks.append(thread)
        thread.start()

    def active_task_count(self) -> int:
        """
        Returns the amount of alive threads.
        @return: An integer that represents how many tasks are alive.
        """
        return sum(task.is_alive() for task in self.tasks)
