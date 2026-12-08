# KIDSSPEAKERS

A Raspberry Pi 5 network audio appliance: RSPlayer provides the music library and browser player; a small control service adds authenticated uploads and temporary NVIDIA Jetson speaker takeover.

> **Hardware note:** Raspberry Pi 5 has no onboard 3.5 mm analogue audio jack. Use a USB audio adapter/DAC with 3.5 mm output, an audio HAT, or HDMI audio extraction. See [hardware setup](docs/HARDWARE.md).

## Project status

This repository was empty when work began. The initial implementation and deployment instructions are being established here. It has not yet been installed or tested on the physical Raspberry Pi or Jetson.

## Planned architecture

- **RSPlayer** (upstream, MIT): music library, playlists, queue, radio, podcasts and responsive browser UI.
- **Caddy**: local HTTP reverse proxy with HTTP Basic Authentication. The default account requested is `USER`; the password is provisioned during installation and should be changed before use.
- **KIDSSPEAKERS control service**: upload API, speaker lease, playback pause/resume and RTP receiver lifecycle.
- **Upload page**: mobile-friendly page at `/upload`, protected by the same Caddy login.
- **Jetson sender**: requests temporary speaker ownership, streams audio over the local Wi-Fi network, sends heartbeats and releases ownership on exit.

## Requirements

- Raspberry Pi 5 running Raspberry Pi OS 64-bit (Bookworm or newer), connected to the same Wi-Fi/hotspot as the phone and Jetson.
- USB audio adapter/DAC with 3.5 mm output (or another supported Pi 5 audio output path).
- Powered/active speakers, or an amplifier for passive speakers. A line/headphone output cannot directly drive passive speakers.
- NVIDIA Jetson with FFmpeg and Python 3 for the sender.

## Setup

Follow `docs/INSTALLATION.md`. The intended player address is `http://<raspberry-pi-ip>/`; song uploads are at `/upload` while connected to the same trusted hotspot.

## Security

- Keep the service on a trusted private Wi-Fi network; do not port-forward it to the internet.
- Change the initial password before sharing access. `KIDS` is weak and must be treated as a temporary bootstrap credential only.
- RSPlayer's web UI itself has no login. It must remain bound to loopback and only be exposed through the authenticated Caddy proxy.
- The Jetson sender must use the same credentials and keep its takeover lease alive. UDP audio is intended for the trusted local network only.

## Upstream

RSPlayer: https://github.com/ljufa/rsplayer (MIT). This project uses RSPlayer as an installed dependency; it does not copy or rebrand the upstream source.
