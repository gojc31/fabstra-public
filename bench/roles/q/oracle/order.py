"""KV.list has no useful order: it follows Python's hash seed, so one run sees one random order. Import this to fix the order from LIST_ORDER."""
import os
from jobq.kv import KV

_list, _down = KV.list, os.environ.get("LIST_ORDER") == "down"
KV.list = lambda self, prefix: sorted(_list(self, prefix), reverse=_down)
