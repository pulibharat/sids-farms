"""One-command launcher for BatchGuard website (default) or legacy Streamlit dashboard (--streamlit)."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

if __name__ == "__main__":
    if "--streamlit" in sys.argv:
        args = [a for a in sys.argv[1:] if a != "--streamlit"]
        raise SystemExit(
            subprocess.call([sys.executable, "-m", "streamlit", "run", str(ROOT / "src" / "app.py"), *args])
        )
    raise SystemExit(
        subprocess.call(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "src.web_api:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8000",
                *sys.argv[1:],
            ]
        )
    )
