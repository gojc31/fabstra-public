"""In-memory stand-in for the hosted key-value store. Do not change this file."""
import json
import threading

MAX_VALUE_BYTES = 8192


class KV:
    """Each method is one atomic network call. Values are JSON. There are no multi-key transactions.

    `hook(op, key)`, if set, runs before every call: tests use it to pause, interleave or crash a client.
    """

    def __init__(self, hook=None):
        self._data = {}
        self._lock = threading.Lock()
        self.hook = hook

    def _call(self, op, key):
        if self.hook:
            self.hook(op, key)

    def get(self, key):
        """The value, or None."""
        self._call("get", key)
        with self._lock:
            text = self._data.get(key)
        return None if text is None else json.loads(text)

    def cas(self, key, expected, new):
        """Set `key` to `new` only if its value equals `expected`. None means absent, on both sides. True if set."""
        self._call("cas", key)
        text = None if new is None else json.dumps(new, sort_keys=True)
        if text is not None and len(text.encode()) > MAX_VALUE_BYTES:
            raise ValueError(f"value of {key} is over {MAX_VALUE_BYTES} bytes")
        with self._lock:
            current = self._data.get(key)
            if current != (None if expected is None else json.dumps(expected, sort_keys=True)):
                return False
            if text is None:
                self._data.pop(key, None)
            else:
                self._data[key] = text
            return True

    def list(self, prefix):
        """Keys that start with `prefix`, in no useful order."""
        self._call("list", prefix)
        with self._lock:
            return sorted((k for k in self._data if k.startswith(prefix)), key=lambda k: hash(k))
