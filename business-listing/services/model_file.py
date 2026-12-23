import json
import struct

import numpy as np


def read_tables(path):
    """Reads a .safetensors file: a length, a JSON list of tables, then the numbers. It cannot hold code."""
    data = path.read_bytes()
    size = struct.unpack("<Q", data[:8])[0]
    tables = json.loads(data[8:8 + size])
    # copy() lines the numbers up in memory. Without it every sum is about ten times slower.
    return {name: np.frombuffer(data, "<f4", offset=8 + size + t["data_offsets"][0],
                                count=int(np.prod(t["shape"]))).reshape(t["shape"]).copy()
            for name, t in tables.items() if t.get("dtype") == "F32"}
