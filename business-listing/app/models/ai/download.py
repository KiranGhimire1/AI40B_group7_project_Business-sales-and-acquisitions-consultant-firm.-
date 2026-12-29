"""Downloads the AI models from Hugging Face (about 3.7 GB) once:  python -m app.models.ai.download

  amazon/chronos-bolt-tiny                      predicts sales
  sentence-transformers/all-MiniLM-L6-v2        understands what an English question means
  ai4bharat-indicconformer-ne-onnx              writes down spoken Nepali
  sherpa-onnx-whisper-base.en                   writes down spoken English (OpenAI Whisper)
  vits-piper-ne_NP-google-medium                speaks Nepali (Piper)
  indictrans2 (two models)                      translate between Nepali and English, for the chat (AI4Bharat)
  Qwen3.5-4B                                    holds an everyday conversation (Alibaba)
  Qwen3.5-2B                                    does that instead on a computer with less than 8 GB of memory

The files are too big for Git, so each computer fetches its own copy. run.bat offers to do that on the first
start (--if-missing). A download that was cut off goes on where it stopped. The app works without them, only
simpler: stock advice uses simple maths, English questions go by their words, there is no
microphone, and the assistant only talks about the business.
"""
import hashlib
import json
import os.path
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path
from urllib.parse import quote

from app.models.ai.graphics_card import GraphicsCard

FOLDER = Path(__file__).parent
FORECAST_FILE = FOLDER / "chronos-bolt-tiny" / "model.safetensors"
MEANING_FILE = FOLDER / "all-MiniLM-L6-v2" / "model.safetensors"
MEANING_WORDS = FOLDER / "all-MiniLM-L6-v2" / "vocab.txt"
HEAR_NEPALI = FOLDER / "hear-nepali"
HEAR_ENGLISH = FOLDER / "hear-english"
SPEAK_NEPALI = FOLDER / "speak-nepali"
TO_NEPALI = FOLDER / "to-nepali"
TO_ENGLISH = FOLDER / "to-english"
CHAT_FILE = FOLDER / "chat" / "Qwen3.5-2B-Q4_K_M.gguf"
BIG_CHAT_FILE = FOLDER / "chat" / "Qwen3.5-4B-Q4_K_M.gguf"
BIG_CHAT_MEMORY = 7_000_000_000  # bytes of memory a computer needs for the big one. "8 GB" is a little less in practice
SITE = "https://huggingface.co"


class Model:
    """A model on Hugging Face at one fixed version, and the files we need from it."""

    PART = 4 * 1024 * 1024  # bytes read at a time
    BIG = 50 * 1024 * 1024  # bytes from which a file shows how far it is
    ATTEMPTS, PAUSE = 5, 3  # seconds between two attempts

    def __init__(self, folder, name, version, wanted):
        self.folder = folder
        self.__name = name
        self.__version = version
        self.__wanted = wanted

    @property
    def __mark(self):
        return self.folder / f"{self.__version}.complete"

    @property
    def is_complete(self):
        """Known without the internet: the mark is only made after every file was checked."""
        return self.__mark.exists()

    def get(self):
        with ThreadPoolExecutor(8) as workers:
            list(workers.map(self.fetch, self.files()))
        self.__mark.touch()

    def files(self):
        """[(name, size, fingerprint)] as published for this version."""
        with urllib.request.urlopen(f"{SITE}/api/models/{self.__name}/revision/{self.__version}?blobs=true", timeout=60) as reply:
            found = json.load(reply)["siblings"]
        return [(f["rfilename"], f["size"], (f.get("lfs") or {}).get("sha256") or f["blobId"])
                for f in found if self.__wanted(f["rfilename"])]

    @staticmethod
    def __fingerprint(size, kind):
        """Big files are published with a SHA-256 fingerprint, small ones with Git's own SHA-1."""
        return hashlib.sha256() if kind == 64 else hashlib.sha1(b"blob %d\0" % size)

    def __is_genuine(self, path, size, fingerprint):
        if path.stat().st_size != size:
            return False
        found = self.__fingerprint(size, len(fingerprint))
        with path.open("rb") as file:
            while part := file.read(self.PART):
                found.update(part)
        return found.hexdigest() == fingerprint

    def fetch(self, file):
        """Saves one file unless it is already here. A file that is not the published one is never kept.
        It is saved in parts, because the biggest one would not fit in the memory of a small computer."""
        name, size, fingerprint = file
        folder = self.folder.absolute()
        path = Path(os.path.normpath(folder / name))  # resolve() answers differently before and after a folder exists
        if not path.is_relative_to(folder):
            raise OSError(f"{name} points outside its folder")
        if path.exists() and self.__is_genuine(path, size, fingerprint):
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        unchecked = path.with_name(path.name + ".part")
        for attempt in range(1, self.ATTEMPTS + 1):
            try:
                self.__receive(name, size, unchecked)
                break
            except (OSError, HTTPException) as error:
                if attempt == self.ATTEMPTS:
                    raise OSError(f"{name}: {error}") from error
                time.sleep(self.PAUSE)
        if not self.__is_genuine(unchecked, size, fingerprint):
            unchecked.unlink()
            raise OSError(f"{name} is not the file that was published, so it was not saved")
        unchecked.replace(path)

    def __receive(self, name, size, unchecked):
        """Adds what is still missing to the unchecked file. It stays there when the connection stops."""
        done = unchecked.stat().st_size if unchecked.exists() else 0
        if done > size:
            unchecked.unlink()
            done = 0
        if done == size and done:
            return
        request = urllib.request.Request(f"{SITE}/{self.__name}/resolve/{self.__version}/{quote(name)}",
                                         headers={"Range": f"bytes={done}-"} if done else {})
        with urllib.request.urlopen(request, timeout=100) as reply:
            if reply.status != 206:  # the site sends the file from the start
                done = 0
            shown = done * 20 // size if size else 0
            with unchecked.open("ab" if done else "wb") as out:
                while part := reply.read(self.PART):
                    out.write(part)
                    done += len(part)
                    if size >= self.BIG and done * 20 // size > shown:
                        shown = done * 20 // size
                        print(f"  {name}: {shown * 5}%", flush=True)
        if done < size:
            raise OSError("the connection stopped")


def speaking_files(name):
    """The voice, and only the parts of its pronunciation data that Nepali and English need."""
    if name.startswith("espeak-ng-data/"):
        return "/voices/" not in name and (not name.endswith("_dict") or name.endswith(("/ne_dict", "/en_dict")))
    return name in ("ne_NP-google-medium.onnx", "tokens.txt", "MODEL_CARD")


def translating_files(name):
    return name in ("config.json", "model.bin", "model.SRC", "model.TGT", "source_vocabulary.json", "target_vocabulary.json")


MODELS = (
    Model(FORECAST_FILE.parent, "amazon/chronos-bolt-tiny", "b2a474ce261ca45f27a2113e01fc731cf34f9095",
          lambda name: name == "model.safetensors"),
    Model(MEANING_FILE.parent, "sentence-transformers/all-MiniLM-L6-v2", "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
          lambda name: name in ("model.safetensors", "vocab.txt")),
    Model(HEAR_NEPALI, "OpenVoiceOS-Model-Exports/ai4bharat-indicconformer-ne-onnx", "5b29dcf7cf27dfc6dbd2e5d2f72583cb9001ddb6",
          lambda name: name in ("model.int8.onnx", "vocab.txt")),
    Model(HEAR_ENGLISH, "csukuangfj/sherpa-onnx-whisper-base.en", "59eea950fc76df2453efb57e6c0fd334548e8ffe",
          lambda name: name in ("base.en-encoder.int8.onnx", "base.en-decoder.int8.onnx", "base.en-tokens.txt")),
    Model(SPEAK_NEPALI, "csukuangfj/vits-piper-ne_NP-google-medium", "0f9c5a81be073c810490427dd3bc5743cca32585", speaking_files),
    Model(TO_NEPALI, "zaidwhys/indictrans2-en-indic-dist-200M-ct2-int8", "abf8512c45febe9cc9fbb30ee781bb3be4f18956", translating_files),
    Model(TO_ENGLISH, "manasdutta04/indictrans2-indic-en-dist-200M-ct2", "42a77c8d182f005185f2b56e57cce2a252a2a928", translating_files),
)
SMALL_CHAT = Model(CHAT_FILE.parent, "unsloth/Qwen3.5-2B-GGUF", "f6d5376be1edb4d416d56da11e5397a961aca8ae",
                   lambda name: name == CHAT_FILE.name)
BIG_CHAT = Model(BIG_CHAT_FILE.parent, "unsloth/Qwen3.5-4B-GGUF", "e87f176479d0855a907a41277aca2f8ee7a09523",
                 lambda name: name == BIG_CHAT_FILE.name)


def wants_them():
    print("\nThe AI models are not complete on this computer. They give the assistant its chat, voice and Nepali.\n"
          "Downloading them takes about 3.7 GB, once. Without them the app starts, but the assistant is simpler.")
    try:
        return input("Download them now? [Y/n] ").strip().lower() in ("", "y", "yes")
    except EOFError:  # nobody is there to answer
        return False


def main(options=()):
    models = (*MODELS, BIG_CHAT if GraphicsCard.computer_memory() >= BIG_CHAT_MEMORY else SMALL_CHAT)
    if "--if-missing" in options and (all(model.is_complete for model in models) or not wants_them()):
        return 0
    try:
        for model in models:
            print(f"{model.folder.name}...", flush=True)
            model.get()
    except (OSError, HTTPException) as error:
        return f"The download stopped: {error}\nStart it again to go on where it stopped."
    print("Done. If the app is open, close it and start it again.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
