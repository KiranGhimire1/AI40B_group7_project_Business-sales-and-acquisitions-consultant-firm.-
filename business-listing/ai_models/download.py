"""Downloads the forecasting model (34.6 MB) once:  python -m ai_models.download

amazon/chronos-bolt-tiny from Hugging Face, Apache 2.0 licence. The file is too big for Git, so each
computer fetches its own copy. Without it the app still works and uses DemandForecaster instead.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

VERSION = "b2a474ce261ca45f27a2113e01fc731cf34f9095"
URL = f"https://huggingface.co/amazon/chronos-bolt-tiny/resolve/{VERSION}/model.safetensors"
SHA256 = "75068728d376d2bec670379eeef4bfb4d24c0cfe24d957451f8d19b447030a32"
MODEL_FILE = Path(__file__).parent / "chronos-bolt-tiny" / "model.safetensors"


def is_genuine(data):
    return hashlib.sha256(data).hexdigest() == SHA256


def main():
    if MODEL_FILE.exists() and is_genuine(MODEL_FILE.read_bytes()):
        print("The model is already here.")
        return 0
    print("Downloading 34.6 MB from huggingface.co...")
    try:
        with urllib.request.urlopen(URL, timeout=60) as response:
            data = response.read()
    except OSError as error:
        return f"The download failed: {error}"
    if not is_genuine(data):
        return "The file is not the one that was published, so it was not saved."
    MODEL_FILE.parent.mkdir(exist_ok=True)
    MODEL_FILE.write_bytes(data)
    print("Done. Restart the app to use it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
