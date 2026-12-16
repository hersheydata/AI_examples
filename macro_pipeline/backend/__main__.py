"""python -m macro_pipeline.backend [--host 127.0.0.1] [--port 8000] [--offline] [--reload]"""

from __future__ import annotations

import argparse
import os


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--offline", action="store_true", help="same as MACRO_NET_MODE=offline: cached HTTP only")
    parser.add_argument("--reload", action="store_true", help="auto-reload on code changes (development)")
    args = parser.parse_args()
    if args.offline:
        os.environ["MACRO_NET_MODE"] = "offline"

    import uvicorn

    uvicorn.run("macro_pipeline.backend.app:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    main()
