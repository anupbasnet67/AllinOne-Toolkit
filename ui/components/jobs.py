"""Run plain functions on a thread pool and get results back on the UI thread."""

from PySide6.QtCore import QObject, QRunnable, Signal


class _JobSignals(QObject):
    finished = Signal(object, str)  # result, error message ("" on success)
    progress = Signal(object, object)


class FunctionJob(QRunnable):
    def __init__(self, fn, args, kwargs):
        super().__init__()
        self.fn, self.args, self.kwargs = fn, args, kwargs
        self.signals = _JobSignals()

    def run(self):
        try:
            result = self.fn(*self.args, **self.kwargs)
        except Exception as error:
            self.signals.finished.emit(None, str(error) or type(error).__name__)
        else:
            self.signals.finished.emit(result, "")


class JobRunner:
    """Starts jobs and keeps them alive until they report back.

    `on_progress`, if given, is passed to the function as a `progress(a, b)` callback that
    is safe to call from the worker thread; it arrives on the UI thread.
    """

    def __init__(self, pool):
        self.pool = pool
        self._running = set()

    def start(self, fn, *args, on_done=None, on_progress=None, **kwargs):
        job = FunctionJob(fn, args, kwargs)
        if on_progress is not None:
            kwargs["progress"] = job.signals.progress.emit
            job.signals.progress.connect(on_progress)

        def finished(result, error):
            self._running.discard(job)
            if on_done is not None:
                on_done(result, error)

        job.signals.finished.connect(finished)
        self._running.add(job)
        self.pool.start(job)
        return job
