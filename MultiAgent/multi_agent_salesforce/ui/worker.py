"""Background worker for parallel Streamlit processing."""
import threading
import queue
from typing import Dict, Any, Callable

class BackgroundWorker:
    def __init__(self):
        self.results = {}
        self.threads = {}
        self.logs = {} # Store live progress messages
        self.lock = threading.Lock()

    def run_task(self, task_id: str, func: Callable, *args, **kwargs):
        with self.lock:
            if task_id in self.threads and self.threads[task_id].is_alive():
                return False
            
            # Inject log callback into the context dictionary (args[1] in process_query)
            def log_callback(*args):
                msg = " ".join(str(a) for a in args)
                with self.lock:
                    if task_id not in self.logs: self.logs[task_id] = []
                    # Avoid duplicate logs if handlers call it multiple times
                    if not self.logs[task_id] or self.logs[task_id][-1] != msg:
                        self.logs[task_id].append(msg)
            
            # Find the context dict in args
            new_args = list(args)
            for i, arg in enumerate(new_args):
                if isinstance(arg, dict) and ('org_id' in arg or 'mode' in arg):
                    arg['stage_callback'] = log_callback
                    break
            
            import contextvars
            ctx_vars = contextvars.copy_context()
            
            thread = threading.Thread(
                target=ctx_vars.run,
                args=(self._execute, task_id, func, tuple(new_args), kwargs),
                daemon=True
            )
            self.threads[task_id] = thread
            thread.start()
            return True

    def _execute(self, task_id, func, args, kwargs):
        try:
            # The handlers/router expect 'context' which contains the callback
            # We already injected it into kwargs here for the task wrapper
            result = func(*args, **kwargs)
            with self.lock:
                self.results[task_id] = {"status": "done", "result": result}
        except Exception as e:
            with self.lock:
                self.results[task_id] = {"status": "error", "error": str(e)}

    def get_logs(self, task_id: str):
        with self.lock:
            return self.logs.get(task_id, [])

    def get_status(self, task_id: str):
        with self.lock:
            if task_id in self.results:
                return self.results[task_id]
            if task_id in self.threads and self.threads[task_id].is_alive():
                return {"status": "running"}
            return {"status": "idle"}

    def clear_task(self, task_id: str):
        with self.lock:
            if task_id in self.results:
                del self.results[task_id]
