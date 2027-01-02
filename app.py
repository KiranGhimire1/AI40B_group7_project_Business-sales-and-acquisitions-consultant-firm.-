"""Starts Bizznalatics, the final app, which is in the business-listing folder:

    python app.py      ->  http://127.0.0.1:5000

The team's first version of the app is still here. Start that one with: python old_app.py
"""
import os
import subprocess
import sys
from pathlib import Path

FOLDER = Path(__file__).resolve().parent / "business-listing"


def main():
    if os.name != "nt":
        return "Follow parts 1 to 3 of business-listing/README.md to start the app on this computer."
    # run.bat makes its own Python environment, with the Python that runs this file.
    path = str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", "")
    try:
        return subprocess.run(["cmd", "/c", r".\run.bat"], cwd=FOLDER, env={**os.environ, "PATH": path}).returncode
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
