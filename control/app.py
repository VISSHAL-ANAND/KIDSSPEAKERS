from __future__ import annotations

import asyncio
import os
import re
import signal
import uuid
from pathlib import Path
from time import monotonic

import websockets
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

RSPLAYER_WS = os.getenv("RSPLAYER_WS", "ws://127.0.0.1:8000/api/ws")
MUSIC_DIR = Path(os.getenv("MUSIC_DIR", "/srv/kidspeakers/music")).resolve()
FFMPEG = os.getenv("FFMPEG", "/usr/bin/ffmpeg")
LEASE_SECONDS = int(os.getenv("LEASE_SECONDS", "30"))
UDP_INPUT = os.getenv(
    "UDP_INPUT",
    "udp://0.0.0.0:5004?fifo_size=1000000&overrun_nonfatal=1",
)
ALLOWED_EXTENSIONS = {".mp3", ".flac", ".wav", ".m4a", ".aac", ".ogg", ".opus"}
MAX_UPLOAD_BYTES = 500 * 1024 * 1024

app = FastAPI(title="KIDSSPEAKERS control", docs_url=None, redoc_url=None)
lock = asyncio.Lock()
receiver: asyncio.subprocess.Process | None = None
lease_deadline = 0.0
lease_active = False
last_error: str | None = None


async def rsplayer_command(command: dict) -> None:
    """Send one upstream RSPlayer UserCommand over its local WebSocket."""
    async with websockets.connect(RSPLAYER_WS, open_timeout=5, close_timeout=2) as ws:
        await ws.send(__import__("json").dumps(command))


async def stop_receiver() -> None:
    global receiver
    process = receiver
    receiver = None
    if process is None or process.returncode is not None:
        return
    process.send_signal(signal.SIGTERM)
    try:
        await asyncio.wait_for(process.wait(), timeout=5)
    except asyncio.TimeoutError:
        process.kill()
        await process.wait()


async def release_locked(resume_music: bool) -> None:
    global lease_active, lease_deadline, last_error
    await stop_receiver()
    was_active = lease_active
    lease_active = False
    lease_deadline = 0.0
    if was_active and resume_music:
        try:
            await rsplayer_command({"Player": "Play"})
        except Exception as exc:
            last_error = f"Could not resume RSPlayer: {exc}"


async def lease_watchdog() -> None:
    global last_error
    while True:
        await asyncio.sleep(1)
        async with lock:
            if lease_active and monotonic() >= lease_deadline:
                await release_locked(resume_music=True)
                last_error = "Jetson lease expired; speaker returned to music mode"
            elif lease_active and receiver is not None and receiver.returncode is not None:
                await release_locked(resume_music=True)
                last_error = "Jetson audio receiver exited; speaker returned to music mode"


@app.on_event("startup")
async def startup() -> None:
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    asyncio.create_task(lease_watchdog())


@app.on_event("shutdown")
async def shutdown() -> None:
    async with lock:
        await release_locked(resume_music=False)


@app.get("/status")
async def status() -> dict:
    async with lock:
        return {
            "mode": "jetson" if lease_active else "music",
            "lease_seconds_remaining": max(0, int(lease_deadline - monotonic())) if lease_active else 0,
            "receiver_running": receiver is not None and receiver.returncode is None,
            "last_error": last_error,
        }


@app.post("/takeover")
async def takeover() -> JSONResponse:
    global receiver, lease_active, lease_deadline, last_error
    async with lock:
        if lease_active:
            raise HTTPException(status_code=409, detail="Speaker is already owned by another Jetson session")
        if not Path(FFMPEG).exists():
            raise HTTPException(status_code=500, detail=f"FFmpeg not found at {FFMPEG}")
        paused_music = False
        try:
            await rsplayer_command({"Player": "Pause"})
            paused_music = True
            await asyncio.sleep(0.5)
            receiver = await asyncio.create_subprocess_exec(
                FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "warning",
                "-i", UDP_INPUT, "-vn", "-ac", "2", "-ar", "48000",
                "-f", "alsa", "default",
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await asyncio.sleep(0.4)
            if receiver.returncode is not None:
                receiver = None
                raise HTTPException(status_code=503, detail="FFmpeg could not open the ALSA default output device")
        except HTTPException:
            await stop_receiver()
            if paused_music:
                try:
                    await rsplayer_command({"Player": "Play"})
                except Exception:
                    pass
            raise
        except Exception as exc:
            await stop_receiver()
            if paused_music:
                try:
                    await rsplayer_command({"Player": "Play"})
                except Exception:
                    pass
            raise HTTPException(status_code=503, detail=f"Could not start speaker takeover: {exc}") from exc
        lease_active = True
        lease_deadline = monotonic() + LEASE_SECONDS
        last_error = None
        return JSONResponse({"ok": True, "mode": "jetson", "lease_seconds": LEASE_SECONDS})


@app.post("/heartbeat")
async def heartbeat() -> dict:
    global lease_deadline
    async with lock:
        if not lease_active:
            raise HTTPException(status_code=409, detail="No active Jetson speaker lease")
        if receiver is None or receiver.returncode is not None:
            await release_locked(resume_music=True)
            raise HTTPException(status_code=409, detail="Audio receiver is no longer running")
        lease_deadline = monotonic() + LEASE_SECONDS
        return {"ok": True, "lease_seconds": LEASE_SECONDS}


@app.post("/release")
async def release() -> dict:
    async with lock:
        if not lease_active:
            return {"ok": True, "mode": "music", "already_released": True}
        await release_locked(resume_music=True)
        return {"ok": True, "mode": "music"}


@app.post("/upload")
async def upload_song(file: UploadFile = File(...)) -> dict:
    filename = Path(file.filename or "").name
    suffix = Path(filename).suffix.lower()
    if not filename or suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Unsupported audio file type")
    safe_stem = re.sub(r"[^A-Za-z0-9._ -]", "_", Path(filename).stem).strip(" .")[:100] or "track"
    destination = MUSIC_DIR / f"{safe_stem}-{uuid.uuid4().hex[:8]}{suffix}"
    total = 0
    try:
        with destination.open("xb") as target:
            while chunk := await file.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail="Maximum upload size is 500 MiB")
                target.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    finally:
        await file.close()
    try:
        await rsplayer_command({"Metadata": {"RescanMetadata": ["", False]}})
    except Exception as exc:
        return {"ok": True, "filename": destination.name, "bytes": total, "scan_requested": False, "scan_error": str(exc)}
    return {"ok": True, "filename": destination.name, "bytes": total, "scan_requested": True}
