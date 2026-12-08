#!/usr/bin/env python3
"""Acquire a KIDSSPEAKERS lease and stream an FFmpeg input to the Pi."""

from __future__ import annotations

import argparse
import base64
import getpass
import json
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit


def post(base_url: str, path: str, user: str, password: str) -> dict:
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    request = urllib.request.Request(
        base_url.rstrip("/") + path,
        data=b"{}",
        headers={"Authorization": f"Basic {token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            return json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")
        raise RuntimeError(f"Control API returned HTTP {exc.code}: {detail}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pi", required=True, help="Pi URL, e.g. http://192.168.1.25")
    parser.add_argument("--user", default="USER")
    parser.add_argument("--password", help="Omit to be prompted securely")
    parser.add_argument("--input", default="pipe:0", help="FFmpeg input: file.wav, default, or pipe:0")
    parser.add_argument("--input-format", help="Optional FFmpeg input format, e.g. alsa, pulse or s16le")
    parser.add_argument("--sample-rate", type=int, default=48000)
    parser.add_argument("--channels", type=int, default=2)
    parser.add_argument("--realtime", action="store_true", help="Throttle file playback to real time")
    args = parser.parse_args()

    parsed = urlsplit(args.pi)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        parser.error("--pi must be an http:// or https:// URL with a hostname")
    password = args.password or getpass.getpass("KIDSSPEAKERS password: ")
    base = args.pi.rstrip("/")
    pi_host = parsed.hostname

    acquired = False
    sender: subprocess.Popen | None = None
    stop_heartbeats = threading.Event()
    heartbeat_error: list[str] = []

    try:
        post(base, "/api/control/takeover", args.user, password)
        acquired = True
        print("Speaker lease acquired. Starting audio stream…", flush=True)

        command = ["ffmpeg", "-hide_banner", "-loglevel", "warning"]
        if args.realtime:
            command += ["-re"]
        if args.input_format:
            command += ["-f", args.input_format, "-ar", str(args.sample_rate), "-ac", str(args.channels)]
        command += [
            "-i", args.input, "-vn", "-ac", "2", "-ar", "48000",
            "-c:a", "aac", "-b:a", "192k", "-f", "mpegts",
            f"udp://{pi_host}:5004?pkt_size=1316",
        ]
        sender = subprocess.Popen(command)

        def heartbeat_loop() -> None:
            while not stop_heartbeats.wait(10):
                try:
                    post(base, "/api/control/heartbeat", args.user, password)
                except Exception as exc:
                    heartbeat_error.append(str(exc))
                    if sender and sender.poll() is None:
                        sender.terminate()
                    break

        heartbeat_thread = threading.Thread(target=heartbeat_loop, daemon=True)
        heartbeat_thread.start()
        while sender.poll() is None:
            if heartbeat_error:
                raise RuntimeError(f"Speaker heartbeat failed: {heartbeat_error[0]}")
            time.sleep(0.25)
        return sender.returncode or 0
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        stop_heartbeats.set()
        if sender and sender.poll() is None:
            sender.send_signal(signal.SIGTERM)
            try:
                sender.wait(timeout=5)
            except subprocess.TimeoutExpired:
                sender.kill()
        if acquired:
            try:
                post(base, "/api/control/release", args.user, password)
                print("Speaker released; music mode restored.", flush=True)
            except Exception as exc:
                print(f"WARNING: could not release speaker cleanly: {exc}", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
