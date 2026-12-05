"""Entry point for the packaged server (PyInstaller). Same as `python -m liangjie_server`.

The packaged server has no console window, so Python starts with no stdout or
stderr. Uvicorn needs both, so they go to server.log in the data folder
(handy when something goes wrong).
"""

import sys

from liangjie_server.config import get_settings


def _log_to_file() -> None:
    if sys.stdout is not None and sys.stderr is not None:
        return
    log_path = get_settings().resolved_data_dir() / "server.log"
    # Keep the log small: start afresh when it passes 2 MB.
    mode = "w" if log_path.exists() and log_path.stat().st_size > 2_000_000 else "a"
    stream = open(log_path, mode, encoding="utf-8", buffering=1)  # noqa: SIM115 - lives as long as the process
    sys.stdout = sys.stdout or stream
    sys.stderr = sys.stderr or stream


if __name__ == "__main__":
    _log_to_file()
    from liangjie_server.__main__ import main

    main()
