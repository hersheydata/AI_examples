"""HTTP access with an on-disk cache, so the pipeline can be re-run offline.

Every request the fetchers in ``sources`` and ``tech_news`` make goes through
:func:`request`. Each successful response is stored under
``data/cache/http/<sha256>.{json,bin}`` (metadata + raw body). What happens on
the next call depends on ``MACRO_NET_MODE``:

* ``online`` (default): fetch; on a network error fall back to the cached copy
  (stale-if-error) and record that it was stale.
* ``offline``: never touch the network; serve the cached copy or raise
  :class:`OfflineMiss`.
* ``refresh``: fetch and never fall back to the cache.

Only the standard library and ``requests`` are used.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path

import requests

from . import config

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) macro-pipeline/1.0"}
TIMEOUT = 40
RETRIES = 3
MODES = ("online", "offline", "refresh")

_lock = threading.Lock()
_stats = {"network": 0, "cache_hit": 0, "stale_fallback": 0, "miss": 0}


class OfflineMiss(RuntimeError):
    """Offline mode and no cached copy of this request."""


def cache_dir() -> Path:
    return Path(os.environ.get("MACRO_CACHE_DIR") or config.DATA_DIR / "cache" / "http")


def mode() -> str:
    value = os.environ.get("MACRO_NET_MODE", "online").strip().lower()
    return value if value in MODES else "online"


def stats() -> dict:
    with _lock:
        return dict(_stats)


def _bump(name: str) -> None:
    with _lock:
        _stats[name] += 1


class Response:
    """The small part of ``requests.Response`` the fetchers use."""

    def __init__(self, url: str, status_code: int, content: bytes, headers: dict, fetched_at: str, from_cache: bool):
        self.url, self.status_code, self.content = url, status_code, content
        self.headers, self.fetched_at, self.from_cache = headers, fetched_at, from_cache

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", errors="replace")

    def json(self):
        return json.loads(self.content)

    def raise_for_status(self) -> None:  # cached/returned responses are always 2xx
        return None


def _key(method: str, url: str, params, body) -> str:
    raw = json.dumps([method.upper(), url, sorted((params or {}).items()), body], sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


def _read(key: str) -> Response | None:
    meta_path, body_path = cache_dir() / f"{key}.json", cache_dir() / f"{key}.bin"
    if not (meta_path.exists() and body_path.exists()):
        return None
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    return Response(meta["url"], meta["status"], body_path.read_bytes(), meta.get("headers", {}), meta["fetched_at"], True)


def _write(key: str, resp: Response) -> None:
    folder = cache_dir()
    folder.mkdir(parents=True, exist_ok=True)
    meta = {"url": resp.url, "status": resp.status_code, "fetched_at": resp.fetched_at,
            "headers": {k: v for k, v in resp.headers.items() if k.lower() == "content-type"}}
    tmp = folder / f"{key}.bin.tmp"
    tmp.write_bytes(resp.content)
    tmp.replace(folder / f"{key}.bin")
    (folder / f"{key}.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")


def request(method: str, url: str, *, params: dict | None = None, json_body=None, headers: dict | None = None,
            validate=None) -> Response:
    """``validate(resp)`` may raise to reject a 2xx body (e.g. an API's own error
    message); a rejected body is not cached and counts as a failed fetch."""
    key = _key(method, url, params, json_body)
    current = mode()
    if current == "offline":
        cached = _read(key)
        if cached is None:
            _bump("miss")
            raise OfflineMiss(f"offline and not cached: {method} {url}")
        _bump("cache_hit")
        return cached

    last_error: Exception | None = None
    for _ in range(RETRIES):
        try:
            raw = requests.request(method, url, params=params, json=json_body, headers={**UA, **(headers or {})}, timeout=TIMEOUT)
            raw.raise_for_status()
            resp = Response(raw.url, raw.status_code, raw.content, dict(raw.headers),
                            datetime.now(timezone.utc).isoformat(timespec="seconds"), False)
            _bump("network")
        except requests.RequestException as exc:  # retry transient failures
            last_error = exc
            continue
        try:
            if validate:
                validate(resp)
        except Exception as exc:  # the API answered with an error: retrying will not help
            last_error = exc
            break
        _write(key, resp)
        return resp
    if current == "online" and (cached := _read(key)) is not None:
        _bump("stale_fallback")
        return cached
    raise last_error  # type: ignore[misc]


def get(url: str, **kwargs) -> Response:
    return request("GET", url, **kwargs)


def post_json(url: str, body, **kwargs) -> Response:
    return request("POST", url, json_body=body, **kwargs)


def cache_summary() -> dict:
    folder = cache_dir()
    files = list(folder.glob("*.bin")) if folder.exists() else []
    newest = None
    for meta in folder.glob("*.json") if folder.exists() else []:
        try:
            fetched = json.loads(meta.read_text(encoding="utf-8"))["fetched_at"]
        except Exception:
            continue
        newest = max(newest or fetched, fetched)
    return {"dir": str(folder), "entries": len(files), "bytes": sum(f.stat().st_size for f in files), "newest": newest}
