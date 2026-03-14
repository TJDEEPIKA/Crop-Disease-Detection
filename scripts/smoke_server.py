from __future__ import annotations

import os
import secrets
import signal
import subprocess
import sys
import time
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image


def _make_dummy_image() -> bytes:
    img = Image.new("RGB", (256, 256), (50, 160, 90))
    bio = BytesIO()
    img.save(bio, format="JPEG", quality=90)
    return bio.getvalue()


def _wait(url: str, timeout_s: float = 30.0) -> None:
    t0 = time.time()
    while True:
        try:
            r = requests.get(url, timeout=2)
            if r.status_code == 200:
                return
        except Exception:
            pass
        if time.time() - t0 > timeout_s:
            raise RuntimeError(f"Server did not become ready: {url}")
        time.sleep(0.5)


def main() -> None:
    host = "127.0.0.1"
    port = 8123
    base = f"http://{host}:{port}"

    env = os.environ.copy()
    env.setdefault("DEV_PIN", "1234")

    log_path = Path(__file__).with_name("smoke_server.log")
    log_fp = log_path.open("w", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "api.main:app", "--host", host, "--port", str(port), "--log-level", "info"],
        env=env,
        stdout=log_fp,
        stderr=log_fp,
    )
    try:
        _wait(f"{base}/health")

        print("== Health ==")
        print(requests.get(f"{base}/health", timeout=5).json())

        print("== Auth ==")
        ident = f"test_{secrets.token_hex(4)}@example.com"
        pw = "secret12"
        r = requests.post(f"{base}/auth/register", json={"identifier": ident, "password": pw, "display_name": "Test"}, timeout=10)
        r.raise_for_status()
        token = r.json()["token"]
        r = requests.get(f"{base}/auth/me", headers={"Authorization": f"Bearer {token}"}, timeout=10)
        r.raise_for_status()
        print("me", r.json()["user"]["identifier"])
        r = requests.post(f"{base}/auth/login", json={"identifier": "developer", "password": env["DEV_PIN"]}, timeout=10)
        if r.status_code >= 400:
            print("developer login failed:", r.status_code, r.text)
            r.raise_for_status()
        print("developer role", r.json()["user"]["role"])

        print("== Predict ==")
        img = _make_dummy_image()
        files = [("files", ("leaf.jpg", img, "image/jpeg"))]
        r = requests.post(f"{base}/predict", files=files, timeout=120)
        r.raise_for_status()
        js = r.json()
        print(js.get("crop_type"), js.get("disease_name"), js.get("final", {}).get("confidence"))

        print("== Multi Diagnose ==")
        files = {
            "leaf": ("leaf.jpg", img, "image/jpeg"),
            "stem": ("stem.jpg", img, "image/jpeg"),
        }
        r = requests.post(f"{base}/multi_diagnose", files=files, timeout=120)
        r.raise_for_status()
        js = r.json()
        print("health_score", js.get("overall", {}).get("health_score"))

        print("== Chat ==")
        r = requests.post(f"{base}/chat", json={"message": "How to prevent fungal disease?"}, timeout=30)
        r.raise_for_status()
        print("provider", r.json().get("provider"))

        print("\nSmoke OK")
    finally:
        if proc.poll() is None:
            try:
                proc.send_signal(signal.SIGINT)
                proc.wait(timeout=5)
            except Exception:
                proc.kill()
        try:
            log_fp.close()
        except Exception:
            pass


def tail_log(path: Path, lines: int = 80) -> str:
    try:
        txt = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""
    parts = txt.splitlines()
    return "\n".join(parts[-lines:])


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        lp = Path(__file__).with_name("smoke_server.log")
        t = tail_log(lp)
        if t:
            print("\n== Server log tail ==")
            print(t)
        raise
