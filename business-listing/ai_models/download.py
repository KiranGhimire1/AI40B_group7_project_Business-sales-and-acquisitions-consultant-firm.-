"""Downloads the AI models from Hugging Face (about 490 MB) once:  python -m ai_models.download

  amazon/chronos-bolt-tiny                      predicts sales
  sentence-transformers/all-MiniLM-L6-v2        understands what an English question means
  ai4bharat-indicconformer-ne-onnx              writes down spoken Nepali
  sherpa-onnx-whisper-base.en                   writes down spoken English (OpenAI Whisper)
  vits-piper-ne_NP-google-medium                speaks Nepali (Piper)

The files are too big for Git, so each computer fetches its own copy. The app works without them, only
simpler: stock advice uses simple maths, English questions go by their words, and there is no microphone.
"""
import hashlib
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

FOLDER = Path(__file__).parent
FORECAST_FILE = FOLDER / "chronos-bolt-tiny" / "model.safetensors"
MEANING_FILE = FOLDER / "all-MiniLM-L6-v2" / "model.safetensors"
MEANING_WORDS = FOLDER / "all-MiniLM-L6-v2" / "vocab.txt"
HEAR_NEPALI = FOLDER / "hear-nepali"
HEAR_ENGLISH = FOLDER / "hear-english"
SPEAK_NEPALI = FOLDER / "speak-nepali"
SITE = "https://huggingface.co"


class Model:
    """A model on Hugging Face at one fixed version, and the files we need from it."""

    def __init__(self, folder, name, version, wanted):
        self.folder = folder
        self.__name = name
        self.__version = version
        self.__wanted = wanted

    def files(self):
        """[(name, size, fingerprint)] as published for this version."""
        with urllib.request.urlopen(f"{SITE}/api/models/{self.__name}/revision/{self.__version}?blobs=true", timeout=60) as reply:
            found = json.load(reply)["siblings"]
        return [(f["rfilename"], f["size"], (f.get("lfs") or {}).get("sha256") or f["blobId"])
                for f in found if self.__wanted(f["rfilename"])]

    @staticmethod
    def __is_genuine(data, size, fingerprint):
        """Big files are published with a SHA-256 fingerprint, small ones with Git's own SHA-1."""
        if len(data) != size:
            return False
        if len(fingerprint) == 64:
            return hashlib.sha256(data).hexdigest() == fingerprint
        return hashlib.sha1(b"blob %d\0" % size + data).hexdigest() == fingerprint

    def fetch(self, file):
        """Saves one file unless it is already here. A file that is not the published one is never saved."""
        name, size, fingerprint = file
        path = (self.folder / name).resolve()
        if not path.is_relative_to(self.folder.resolve()):
            raise OSError(f"{name} points outside its folder")
        if path.exists() and self.__is_genuine(path.read_bytes(), size, fingerprint):
            return
        with urllib.request.urlopen(f"{SITE}/{self.__name}/resolve/{self.__version}/{quote(name)}", timeout=100) as reply:
            data = reply.read()
        if not self.__is_genuine(data, size, fingerprint):
            raise OSError(f"{name} is not the file that was published, so it was not saved")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def speaking_files(name):
    """The voice, and only the parts of its pronunciation data that Nepali and English need."""
    if name.startswith("espeak-ng-data/"):
        return "/voices/" not in name and (not name.endswith("_dict") or name.endswith(("/ne_dict", "/en_dict")))
    return name in ("ne_NP-google-medium.onnx", "tokens.txt", "MODEL_CARD")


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
)


def main():
    try:
        for model in MODELS:
            print(f"{model.folder.name}...", flush=True)
            with ThreadPoolExecutor(8) as workers:
                list(workers.map(model.fetch, model.files()))
    except OSError as error:
        return f"The download failed: {error}"
    print("Done. Restart the app to use the models.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
