"""Keeps the live tests inside the free limit, and makes them use the main model only."""
import os
import sys
import threading
import time
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["GEMINI_BACKUP_MODEL"] = ""
import gemini_reader  # noqa: E402

REQUESTS_A_MINUTE = 14  # the free tier allows 15
recent, lock = deque(), threading.Lock()
real_ask = gemini_reader._ask


def wait_for_slot():
    while True:
        with lock:
            now = time.monotonic()
            while recent and now - recent[0] > 61:
                recent.popleft()
            if len(recent) < REQUESTS_A_MINUTE:
                recent.append(now)
                return
        time.sleep(0.5)


def paced_ask(*args):
    """Wait for a free slot, then ask Gemini. Retry only if Gemini is down, never because of its answer."""
    for pause in (4, 10, None):
        wait_for_slot()
        try:
            return real_ask(*args)
        except gemini_reader.AIUnavailable:
            if pause is None:
                raise
            time.sleep(pause)


gemini_reader._ask = paced_ask
