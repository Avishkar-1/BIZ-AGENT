"""Optional standard-library daily scheduler; reminder creation is internal only."""
import os
import threading
import time
from datetime import datetime, timedelta
from backend.automation import run_daily_checks

_stop = threading.Event()
_thread = None

def _worker():
    hour = max(0, min(23, int(os.getenv("BIZAGENT_SCHEDULE_HOUR", "8"))))
    minute = max(0, min(59, int(os.getenv("BIZAGENT_SCHEDULE_MINUTE", "0"))))
    while not _stop.is_set():
        now = datetime.now()
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target <= now:
            target += timedelta(days=1)
        if _stop.wait((target - now).total_seconds()):
            break
        try:
            run_daily_checks()
        except Exception as exc:
            # Keep scheduler alive; the API activity log may be inspected for successful runs.
            print(f"BizAgent scheduled check failed: {type(exc).__name__}")

def start_scheduler():
    global _thread
    if _thread and _thread.is_alive():
        return _thread
    _stop.clear()
    _thread = threading.Thread(target=_worker, name="bizagent-daily-reminders", daemon=True)
    _thread.start()
    return _thread

def stop_scheduler():
    _stop.set()
