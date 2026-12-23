"""Slows down repeated attempts, such as guessing a password or flooding a form."""
import threading
import time


class RateLimiter:
    """Allows `limit` attempts per key inside a moving window of `window` seconds.

    Attempts are kept in memory, so they reset when the app restarts and are not
    shared between several server processes. That is enough for one Flask server.
    """

    MAX_KEYS = 10_000  # stops an attacker filling the memory with made-up keys

    def __init__(self, limit, window, clock=time.monotonic):
        self.__limit = limit
        self.__window = window
        self.__clock = clock
        self.__attempts = {}  # key -> list of attempt times, oldest first
        self.__lock = threading.Lock()  # Flask serves requests from several threads

    def __recent(self, key):
        oldest_allowed = self.__clock() - self.__window
        return [t for t in self.__attempts.get(key, ()) if t > oldest_allowed]

    def is_blocked(self, key):
        with self.__lock:
            return len(self.__recent(key)) >= self.__limit

    def record(self, key):
        with self.__lock:
            if key not in self.__attempts and len(self.__attempts) >= self.MAX_KEYS:
                self.__forget_old_keys()
            self.__attempts[key] = (self.__recent(key) + [self.__clock()])[-self.__limit:]

    def clear(self, key):
        with self.__lock:
            self.__attempts.pop(key, None)

    def __forget_old_keys(self):
        self.__attempts = {k: recent for k in self.__attempts if (recent := self.__recent(k))}
        while len(self.__attempts) >= self.MAX_KEYS:
            self.__attempts.pop(next(iter(self.__attempts)))
