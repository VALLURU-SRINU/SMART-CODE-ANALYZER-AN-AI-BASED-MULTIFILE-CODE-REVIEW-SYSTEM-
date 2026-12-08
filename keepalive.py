"""
keepalive.py
Render's free plan puts a web service to sleep after 15 minutes without visitors.
This visits the app's own public address every 10 minutes so it stays awake.
It does nothing on your computer (RENDER_EXTERNAL_URL exists only on Render).
"""

import os
import time
import urllib.request

INTERVAL_SECONDS = 600


def ping(url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{url}/_stcore/health", timeout=30) as response:
            return response.status == 200
    except OSError as e:
        print(f"keepalive: ping failed ({e})", flush=True)
        return False


def main() -> None:
    url = (os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
    if not url:
        print("keepalive: not running on Render, nothing to do.", flush=True)
        return
    print("keepalive: started", flush=True)
    while True:
        time.sleep(INTERVAL_SECONDS)
        ping(url)


if __name__ == "__main__":
    main()
