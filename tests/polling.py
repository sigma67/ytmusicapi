import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def poll_until(
    fetch: Callable[[], T], condition: Callable[[T], bool], attempts: int = 10, delay: float = 1.5
) -> T:
    """Fetch until the condition holds, since YTM reads can lag behind a successful write.

    Returns the last result either way, so the caller's assertion can report the mismatch.
    """
    result = fetch()
    for _ in range(attempts - 1):
        if condition(result):
            break
        time.sleep(delay)
        result = fetch()
    return result
