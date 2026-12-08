# Installation

This is the first deployment guide for Raspberry Pi OS 64-bit (arm64). The repository code has not yet been tested on the user's physical Pi/Jetson, so follow the checks below and do not expose RSPlayer directly to Wi-Fi.

## 1. Network and hardware

1. Enable a phone hotspot and connect both the Raspberry Pi and Jetson to it.
2. Find the Pi address with `hostname -I`; reserve that address in the hotspot/router if possible.
3. Follow [HARDWARE.md](HARDWARE.md). Raspberry Pi 4 has no built-in analogue jack. A USB audio DAC/adapter with 3.5 mm output is the simplest option.
4. Confirm the DAC appears with `aplay -l`.

## 2. Install Docker and RSPlayer

RSPlayer's upstream project publishes an ARM64-compatible Docker image and documents its audio-device passthrough. This project uses that image without copying or modifying its source.

Install Docker Engine and the Compose plugin using the packages available for your Raspberry Pi OS release. On supported Debian-based images:

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-v2 ffmpeg caddy python3-venv git
sudo systemctl enable --now docker
docker compose version
```

If `docker-compose-v2` is unavailable in your OS repositories, follow Docker's official Debian installation instructions for the Compose plugin.

The repository's `docker-compose.yml`:
- maps the RSPlayer web port to 127.0.0.1:8000 only;
- passes /dev/snd into the container;
- mounts /srv/kidspeakers/music read-only for RSPlayer;
- persists RSPlayer data in a Docker volume.

## 3. Install this repository's control service
## 3. Install this repository's control service

Clone the repository to the path expected by the included systemd unit:

```bash
sudo git clone https://github.com/VISSHAL-ANAND/KIDSSPEAKERS.git /opt/kidspeakers
sudo useradd --system --home-dir /var/lib/kidspeakers --create-home --shell /usr/sbin/nologin --groups audio kidspeakers
sudo install -d -o kidspeakers -g audio -m 2775 /srv/kidspeakers/music
sudo python3 -m venv /opt/kidspeakers/.venv
sudo /opt/kidspeakers/.venv/bin/pip install -r /opt/kidspeakers/requirements.txt
sudo install -m 0644 /opt/kidspeakers/systemd/kidspeakers-control.service /etc/systemd/system/
```

If the `kidspeakers` account already exists, skip the `useradd` command.

## 4. Configure the RSPlayer container

The Compose file already binds RSPlayer to loopback, so it cannot be reached directly from other Wi-Fi devices. Install and enable the included systemd unit:

```bash
sudo install -m 0644 /opt/kidspeakers/systemd/rsplayer-compose.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now rsplayer-compose.service
sudo docker compose -f /opt/kidspeakers/docker-compose.yml ps
```

Check that the host port is loopback-only:

```bash
sudo ss -lntp | grep 8000
```

The expected binding is 127.0.0.1:8000, not 0.0.0.0:8000.

## 5. Configure the authenticated web entry point

Generate a Caddy password hash. The requested bootstrap credentials are USER / KIDS; KIDS is weak, so use a stronger password if possible:

```bash
caddy hash-password --plaintext 'KIDS'
```

Copy the generated hash into `/etc/caddy/Caddyfile`:

```caddy
:80 {
    basic_auth {
        USER REPLACE_WITH_GENERATED_HASH
    }

    handle_path /api/control/* {
        reverse_proxy 127.0.0.1:8090
    }

    handle /upload* {
        root * /opt/kidspeakers/web
        try_files {path} /upload.html
        file_server
    }

    reverse_proxy 127.0.0.1:8000
}
```

Validate and start the services:

```bash
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl daemon-reload
sudo systemctl enable --now docker rsplayer-compose.service kidspeakers-control.service caddy
sudo systemctl reload caddy
```

Only Caddy on TCP 80 should be reachable from other devices. Ports 8000 and 8090 must remain loopback-only.

## 6. Configure RSPlayer

1. Open `http://<PI_IP>/` and log in through Caddy to complete initial setup.
2. In Settings → Music Library, add `/srv/kidspeakers/music` as a local music directory.
3. In Settings → Playback, select the USB DAC's ALSA output device.
4. Verify that RSPlayer can play a local audio file through the speakers.
5. Confirm the container can read `/music` and access `/dev/snd`.

## 7. Verify the web player and upload

From a phone connected to the same hotspot, open `http://<PI_IP>/` and log in with the Caddy credentials. Use `http://<PI_IP>/upload` to open the mobile-friendly song upload page. It posts the selected file to the companion upload API, which saves it to `/srv/kidspeakers/music` and requests an incremental RSPlayer library scan.

## 8. Jetson takeover

Install FFmpeg and Python 3 on the Jetson. Copy `jetson/stream_audio.py` to the Jetson, then run:

```bash
python3 stream_audio.py --pi http://<PI_IP> --user USER --input input.wav --realtime
```

The script prompts for the password, acquires the speaker lease, streams audio to UDP port 5004, sends heartbeats and releases the speaker when the sender exits. For a live ALSA source, use `--input-format alsa --input default` instead of the file input.

## 9. Mandatory validation

- [ ] Login is required from a second LAN device.
- [ ] Port 8000 is not reachable from another LAN device.
- [ ] Port 8090 is not reachable from another LAN device.
- [ ] Uploaded MP3/FLAC/WAV appears in RSPlayer after scanning.
- [ ] Normal music plays through the USB DAC.
- [ ] Jetson takeover pauses music and plays the incoming audio.
- [ ] Releasing or killing the sender restores music mode.
- [ ] Killing the sender without release causes the 30-second lease timeout to restore music mode.

## Security

Do not port-forward TCP 80 or UDP 5004 to the public internet. Basic Authentication over plain HTTP is not encrypted; use only a trusted private hotspot/LAN. UDP audio itself is not encrypted. Use a stronger password than KIDS for any network you do not fully trust.

## Current validation status

The GitHub repository has not been installed on the user's Raspberry Pi 4 or NVIDIA Jetson. The service, audio device selection, FFmpeg transport, RSPlayer command integration and upload/rescan path still require physical-device tests.