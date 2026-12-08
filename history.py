"""
history.py
Prediction history stored as a CSV file.

  * Google Drive, when HISTORY_SCRIPT_URL and HISTORY_SCRIPT_KEY are set. The app
    talks to a small Apps Script in your Drive account (drive_script.gs). Use
    this on Render, whose free plan erases local files on every restart.
  * otherwise history.csv next to this file
"""

import csv
import io
import json
import os
import tempfile
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv

load_dotenv()

HISTORY_PATH = Path(
    os.getenv("HISTORY_CSV") or Path(__file__).resolve().parent / "history.csv"
)

FIELDS = [
    "id", "timestamp", "project", "file", "language", "status", "score",
    "bugs", "errors", "recommendations", "model", "notes", "code", "result_json",
]

MAX_CODE_CHARS = 100_000
_ENCODING = "utf-8-sig"          # opens correctly in Excel
_lock = threading.Lock()
csv.field_size_limit(10_000_000)  # code cells are bigger than the 128 KB default

DRIVE_VARS = ("HISTORY_SCRIPT_URL", "HISTORY_SCRIPT_KEY")
MAX_DRIVE_BYTES = 9_500_000   # Apps Script cannot write a file above 10 MB
CACHE_SECONDS = 30            # avoids reading the Drive file on every click
_cache: dict[str, Any] = {"data": None, "time": 0.0}


class HistoryError(RuntimeError):
    """The CSV could not be read or written."""


def now() -> datetime:
    """Local time for the user, even when the server runs in UTC."""
    try:
        return datetime.now(ZoneInfo(os.getenv("APP_TIMEZONE") or "Asia/Kolkata"))
    except (KeyError, ValueError):
        return datetime.now()


# ---------------------------------------------------------------
# Google Drive storage (through your Apps Script web app)
# ---------------------------------------------------------------
def _drive_config() -> dict[str, str] | None:
    values = {name: (os.getenv(name) or "").strip() for name in DRIVE_VARS}
    if not any(values.values()):
        return None
    missing = [name for name, value in values.items() if not value]
    if missing:   # never fall back silently: that history would be lost on Render
        raise HistoryError("Google Drive setup is incomplete. Missing: " + ", ".join(missing))
    if not values["HISTORY_SCRIPT_URL"].endswith("/exec"):
        raise HistoryError("HISTORY_SCRIPT_URL must be the web app URL ending in /exec.")
    return values


def storage_label() -> str:
    return "Google Drive" if any(os.getenv(n) for n in DRIVE_VARS) else HISTORY_PATH.name


def _script_call(config: dict[str, str], action: str, **data: Any) -> dict[str, Any]:
    """Send one request to the script. Retries once: read and write are repeatable."""
    payload = {"key": config["HISTORY_SCRIPT_KEY"], "action": action, **data}
    for attempt in (1, 2):
        try:
            response = requests.post(config["HISTORY_SCRIPT_URL"], json=payload, timeout=60)
            if response.status_code < 500 or attempt == 2:
                break
        except requests.RequestException as e:
            if attempt == 2:
                # the URL is a secret, so it is not shown in the message
                raise HistoryError(
                    f"Could not reach Google Drive ({type(e).__name__})."
                ) from None
        time.sleep(2)
    try:
        body = response.json()
    except ValueError:
        raise HistoryError(
            "The Google script did not answer correctly "
            f"(HTTP {response.status_code}). In the deployment, set 'Who has access' "
            "to 'Anyone' and use the URL ending in /exec."
        ) from None
    if not body.get("ok"):
        raise HistoryError(f"Google Drive script error: {body.get('error', 'unknown')}")
    return body


# ---------------------------------------------------------------
# Reading and writing the CSV
# ---------------------------------------------------------------
def _read_bytes(fresh: bool) -> bytes:
    config = _drive_config()
    if config is None:
        try:
            return HISTORY_PATH.read_bytes() if HISTORY_PATH.exists() else b""
        except OSError as e:
            raise HistoryError(f"Could not read the history: {e}") from e
    age = time.time() - _cache["time"]
    if not fresh and _cache["data"] is not None and age < CACHE_SECONDS:
        return _cache["data"]
    content = _script_call(config, "read").get("content")
    if not isinstance(content, str):
        raise HistoryError("The Google script returned no file content.")
    data = content.encode("utf-8")
    _cache.update(data=data, time=time.time())
    return data


def _read(fresh: bool = True) -> list[dict[str, str]]:
    """fresh=True before every change, so we never overwrite with old data."""
    text = _read_bytes(fresh).decode(_ENCODING, errors="replace")
    if not text.strip():
        return []
    try:
        reader = csv.DictReader(io.StringIO(text, newline=""))
        if reader.fieldnames != FIELDS:
            raise HistoryError(
                "The history CSV has unexpected columns. Rename or delete it, then try again."
            )
        return list(reader)
    except csv.Error as e:
        raise HistoryError(f"The history CSV is damaged: {e}") from e


def _to_csv(rows: list[dict[str, str]]) -> bytes:
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode(_ENCODING, errors="replace")


def _write(rows: list[dict[str, str]]) -> None:
    data = _to_csv(rows)
    config = _drive_config()
    if config is not None:
        if len(data) > MAX_DRIVE_BYTES:
            raise HistoryError(
                "The history file is full (about 10 MB). Delete old records on the "
                "History page, or download the CSV and then delete all."
            )
        try:
            _script_call(config, "write", content=data.decode("utf-8"))
        except HistoryError as e:
            _cache["data"] = None
            raise HistoryError(f"Could not save to Google Drive: {e}") from e
        _cache.update(data=data, time=time.time())
        return

    # local file: write a temp file first, so a crash cannot leave half a CSV
    tmp = None
    try:
        HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=HISTORY_PATH.parent, suffix=".tmp")
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, HISTORY_PATH)
    except OSError as e:
        raise HistoryError(
            f"Could not save {HISTORY_PATH.name}. If it is open in Excel, "
            f"close it and try again. ({e})"
        ) from e
    finally:
        if tmp and os.path.exists(tmp):
            os.remove(tmp)


def load() -> list[dict[str, Any]]:
    """All records, newest first, with numbers and the result JSON decoded."""
    with _lock:
        rows = _read(fresh=False)

    records = []
    for row in reversed(rows):
        record: dict[str, Any] = dict(row)
        for key in ("bugs", "errors", "recommendations"):
            record[key] = int(row[key]) if (row[key] or "").isdigit() else 0
        record["score"] = int(row["score"]) if (row["score"] or "").isdigit() else None
        try:
            record["result"] = json.loads(row["result_json"])
        except (TypeError, json.JSONDecodeError):
            record["result"] = {}
        records.append(record)
    return records


def add(
    *, project: str, file: str, language: str, code: str,
    result: dict[str, Any], model: str, notes: str,
) -> str:
    """Append one prediction and return its id."""
    record_id = uuid.uuid4().hex[:12]
    score = result.get("overall_score")
    if len(code) > MAX_CODE_CHARS:
        code = code[:MAX_CODE_CHARS] + "\n... (truncated in history)"

    row = {
        "id": record_id,
        "timestamp": now().strftime("%Y-%m-%d %H:%M:%S"),
        "project": project,
        "file": file,
        "language": language,
        "status": result.get("status", "ok"),
        "score": "" if score is None else str(score),
        "bugs": str(len(result.get("bugs", []))),
        "errors": str(len(result.get("errors", []))),
        "recommendations": str(len(result.get("recommendations", []))),
        "model": model,
        "notes": notes,
        "code": code.replace("\x00", ""),
        "result_json": json.dumps(result, ensure_ascii=False),
    }
    with _lock:
        _write(_read() + [row])
    return record_id


def delete(ids: Iterable[str]) -> int:
    """Delete records by id. Returns how many were removed."""
    ids = set(ids)
    with _lock:
        rows = _read()
        kept = [r for r in rows if r["id"] not in ids]
        if len(kept) != len(rows):
            _write(kept)
    return len(rows) - len(kept)


def clear() -> None:
    with _lock:
        _write([])


def raw_csv() -> bytes:
    with _lock:
        return _read_bytes(fresh=False)
