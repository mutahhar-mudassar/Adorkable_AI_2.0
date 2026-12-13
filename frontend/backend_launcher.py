"""
Start the Adorkable AI backend from inside the Streamlit app when it isn't running yet.

Why: Streamlit Community Cloud runs one program (the Streamlit app). The frontend
talks to the FastAPI backend on 127.0.0.1:8006, so on Streamlit Cloud the frontend
starts the backend itself, once per server, in a background thread.

Locally nothing changes: if a backend is already listening on port 8006 (for example
the window RUN_DEMO.bat opens), it is used and nothing new is started.
Set ADORKABLE_NO_EMBEDDED_BACKEND=1 to turn this off completely (Docker does).
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
HOST, PORT = "127.0.0.1", 8006


def _backend_up(timeout: float = 0.4) -> bool:
    try:
        with socket.create_connection((HOST, PORT), timeout=timeout):
            return True
    except OSError:
        return False


def _secrets_to_env() -> None:
    """Make Streamlit secrets (SECRET_KEY, DEMO_ACCOUNTS, OPENWEATHER_API_KEY, ...) visible to the backend."""
    try:
        for key, value in st.secrets.items():
            if isinstance(value, (str, int, float)) and key.isupper():
                os.environ.setdefault(key, str(value))
    except Exception:
        pass  # no secrets file: fine


@st.cache_resource(show_spinner="Starting Adorkable AI…")
def _start_backend() -> str:
    if _backend_up():
        return "already running"

    _secrets_to_env()
    # Absolute paths, so it works whatever folder Streamlit was started from
    os.environ.setdefault("DATABASE_URL", f"sqlite:///{(ROOT / 'adorkable.db').as_posix()}")
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))

    # Demo accounts (separate process so it doesn't share the backend's event loop)
    try:
        result = subprocess.run([sys.executable, "seed_demo_profiles.py"], cwd=ROOT,
                                capture_output=True, text=True, timeout=300)
        print(result.stdout or "", result.stderr or "", flush=True)
    except Exception as exc:
        print(f"Demo accounts were not created: {exc}", flush=True)

    def _serve() -> None:
        import uvicorn
        uvicorn.run("backend.main:app", host=HOST, port=PORT, log_level="warning")

    threading.Thread(target=_serve, name="adorkable-backend", daemon=True).start()
    for _ in range(240):  # wait up to 2 minutes for the first start
        if _backend_up():
            return "started"
        time.sleep(0.5)
    return "starting"


def ensure_backend() -> None:
    """Call at the top of every page; does nothing after the first call."""
    if os.getenv("ADORKABLE_NO_EMBEDDED_BACKEND"):
        return
    _start_backend()
