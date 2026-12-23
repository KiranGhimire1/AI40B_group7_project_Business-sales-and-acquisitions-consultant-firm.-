"""Runs the Hugging Face forecasting model amazon/chronos-bolt-tiny (Apache 2.0) with numpy.

The model reads a list of past numbers and predicts the next 64. It works on this computer, needs no
graphics card, and sends nothing anywhere. The steps follow the model's published code:
https://github.com/amazon-science/chronos-forecasting
"""
import json
import struct

import numpy as np


class ChronosModel:
    """A small T5 transformer: the encoder reads the past, the decoder writes the forecast."""

    PATCH = 16         # days read together as one step
    LONGEST = 2048     # the most past days it can read
    AHEAD = 64         # days it predicts
    LEVELS = 9         # it gives 9 forecasts per day, from cautious (10%) to hopeful (90%)
    LAYERS, HEADS = 4, 4
    BUCKETS, FARTHEST = 32, 128

    def __init__(self, path):
        self.__weights = self.__read(path)

    @staticmethod
    def __read(path):
        """A .safetensors file is a length, a JSON list of tables, then the numbers. It cannot hold code."""
        data = path.read_bytes()
        size = struct.unpack("<Q", data[:8])[0]
        tables = json.loads(data[8:8 + size])
        tables.pop("__metadata__", None)
        return {name: np.frombuffer(data, "<f4", offset=8 + size + t["data_offsets"][0],
                                    count=int(np.prod(t["shape"]))).reshape(t["shape"])
                for name, t in tables.items()}

    # ---------- the parts of the network ----------
    def __norm(self, x, name):
        return x / np.sqrt((x ** 2).mean(-1, keepdims=True) + 1e-6) * self.__weights[f"{name}.weight"]

    def __residual_block(self, x, name):
        def linear(value, layer):
            return value @ self.__weights[f"{name}.{layer}.weight"].T + self.__weights[f"{name}.{layer}.bias"]
        return linear(np.maximum(linear(x, "hidden_layer"), 0), "output_layer") + linear(x, "residual_layer")

    def __feed_forward(self, x, name):
        hidden = np.maximum(self.__norm(x, f"{name}.layer_norm") @ self.__weights[f"{name}.DenseReluDense.wi.weight"].T, 0)
        return x + hidden @ self.__weights[f"{name}.DenseReluDense.wo.weight"].T

    def __attention(self, x, source, name, bias=0.0):
        """Each step of x looks at every step of source and takes what is useful."""
        def split(value, part):
            return (value @ self.__weights[f"{name}.{part}.weight"].T).reshape(len(value), self.HEADS, -1).swapaxes(0, 1)
        q, k, v = split(x, "q"), split(source, "k"), split(source, "v")
        scores = q @ k.swapaxes(1, 2) + bias  # T5 does not divide by the square root of the size
        share = np.exp(scores - scores.max(-1, keepdims=True))
        share /= share.sum(-1, keepdims=True)
        return (share @ v).swapaxes(0, 1).reshape(len(x), -1) @ self.__weights[f"{name}.o.weight"].T

    def __position_bias(self, steps):
        """How much each head cares about steps that are near or far, before or after."""
        away = np.arange(steps)[None, :] - np.arange(steps)[:, None]
        half = self.BUCKETS // 2
        near, distance = half // 2, np.abs(away)
        far = near + (np.log(np.maximum(distance, 1) / near) / np.log(self.FARTHEST / near) * (half - near)).astype(int)
        bucket = np.where(distance < near, distance, np.minimum(far, half - 1)) + half * (away > 0)
        table = self.__weights["encoder.block.0.layer.0.SelfAttention.relative_attention_bias.weight"]
        return table[bucket].transpose(2, 0, 1)

    # ---------- the forecast ----------
    def predict(self, history):
        """Returns a table of 9 rows (cautious to hopeful) by 64 days."""
        past = np.asarray(history, dtype=np.float32)[-self.LONGEST:]
        centre, spread = past.mean(), past.std() or 1e-5
        blank = -len(past) % self.PATCH  # fill the front so the length divides by 16
        values = np.concatenate([np.zeros(blank), (past - centre) / spread]).reshape(-1, self.PATCH)
        known = np.concatenate([np.zeros(blank), np.ones(len(past))]).reshape(-1, self.PATCH)

        x = self.__residual_block(np.hstack([values, known]).astype(np.float32), "input_patch_embedding")
        x = np.vstack([x, self.__weights["shared.weight"][1]])
        bias = self.__position_bias(len(x))
        for i in range(self.LAYERS):
            name = f"encoder.block.{i}.layer"
            seen = self.__norm(x, f"{name}.0.layer_norm")
            x = x + self.__attention(seen, seen, f"{name}.0.SelfAttention", bias)
            x = self.__feed_forward(x, f"{name}.1")
        past_read = self.__norm(x, "encoder.final_layer_norm")

        y = self.__weights["shared.weight"][:1]
        for i in range(self.LAYERS):
            name = f"decoder.block.{i}.layer"
            seen = self.__norm(y, f"{name}.0.layer_norm")
            y = y + self.__attention(seen, seen, f"{name}.0.SelfAttention")
            y = y + self.__attention(self.__norm(y, f"{name}.1.layer_norm"), past_read, f"{name}.1.EncDecAttention")
            y = self.__feed_forward(y, f"{name}.2")
        y = self.__norm(y, "decoder.final_layer_norm")
        return self.__residual_block(y, "output_patch_embedding").reshape(self.LEVELS, self.AHEAD) * spread + centre
