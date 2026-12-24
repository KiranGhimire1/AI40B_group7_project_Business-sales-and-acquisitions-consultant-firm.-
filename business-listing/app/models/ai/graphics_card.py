"""Finds out whether this computer has a graphics card that can run the conversation model.

llama.cpp, the program that runs the model, lists the cards through Vulkan. That works for NVIDIA, AMD and Intel,
and unlike CUDA it comes with the normal driver of the card.
"""
import ctypes
from pathlib import Path


class GraphicsCard:
    OWN_MEMORY = 1  # llama.cpp's number for a card with its own memory. One that borrows from the computer is slower.

    @classmethod
    def free_memory(cls):
        """Free memory of the best card in bytes. 0 if there is no card, or no llama.cpp that can use one."""
        try:
            import llama_cpp
            base, devices = (ctypes.CDLL(str(cls.__library(Path(llama_cpp.__file__).parent / "lib", name)))
                             for name in ("ggml-base", "ggml"))
            llama_cpp.llama_backend_init()
            devices.ggml_backend_dev_count.restype = ctypes.c_size_t
            devices.ggml_backend_dev_get.argtypes = [ctypes.c_size_t]
            devices.ggml_backend_dev_get.restype = ctypes.c_void_p
            base.ggml_backend_dev_type.argtypes = [ctypes.c_void_p]
            base.ggml_backend_dev_memory.argtypes = [ctypes.c_void_p] + [ctypes.POINTER(ctypes.c_size_t)] * 2
            found = [devices.ggml_backend_dev_get(i) for i in range(devices.ggml_backend_dev_count())]
            return max((cls.__free(base, card) for card in found if base.ggml_backend_dev_type(card) == cls.OWN_MEMORY), default=0)
        except (ImportError, OSError, RuntimeError, AttributeError):
            return 0

    @staticmethod
    def __library(folder, name):
        """ggml.dll on Windows, libggml.so on Linux, libggml.dylib on a Mac."""
        for file in (f"{name}.dll", f"lib{name}.so", f"lib{name}.dylib"):
            if (folder / file).exists():
                return folder / file
        raise OSError(f"{name} is missing")

    @staticmethod
    def __free(base, card):
        free, total = ctypes.c_size_t(), ctypes.c_size_t()
        base.ggml_backend_dev_memory(card, ctypes.byref(free), ctypes.byref(total))
        return free.value
