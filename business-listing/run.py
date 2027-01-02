"""Starts Bizznalatics:  python run.py      ->  http://127.0.0.1:5000"""
import socket
import sys

from app import create_app

PORT = 5000


def port_is_taken():
    with socket.socket() as test:
        return test.connect_ex(("127.0.0.1", PORT)) == 0


if __name__ == "__main__":
    if port_is_taken():  # Windows would let both run, and the browser would show the other one
        sys.exit(f"Another app is already open on port {PORT}. Close its window or press Ctrl+C in it, then start this again.")
    create_app().run(port=PORT)
