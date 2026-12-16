"""Wall clock used by the game. Tests replace real_now with a fake clock."""

import time


def real_now():
    """Return the current Unix time in seconds (float)."""
    return time.time()
