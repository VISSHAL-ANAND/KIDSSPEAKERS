# Installation

Deployment instructions are being prepared for Raspberry Pi OS 64-bit. Do not run an unverified installer on a production Pi.

## Network preparation
1. Enable a phone hotspot and connect both Raspberry Pi and Jetson to it.
2. Find the Pi address with hostname -I.
3. Prefer a DHCP reservation so the Jetson always reaches the same address.
4. Keep the hotspot private; do not expose the player through router port forwarding.

## Audio preparation
Follow HARDWARE.md. Raspberry Pi 5 has no built-in analogue jack. Confirm pactl info and pactl list short sinks work before enabling takeover.

## RSPlayer
RSPlayer upstream documents ARM64 support and an official Debian package repository:
- https://github.com/ljufa/rsplayer
- https://github.com/ljufa/rsplayer/blob/main/docs/installation.md

The headless RSPlayer server has no web UI login. The intended deployment binds it to loopback and exposes it only through Caddy authentication.

## First-run checklist
- [ ] Install RSPlayer and confirm it plays locally through the selected DAC.
- [ ] Configure its music source as /srv/kidspeakers/music.
- [ ] Set its audio interface to the PipeWire/PulseAudio default output.
- [ ] Start the KIDSSPEAKERS control service on loopback.
- [ ] Start Caddy with Basic Authentication and confirm the browser login is required.
- [ ] Upload a small MP3 and verify it appears after a library scan.
- [ ] Test Jetson takeover, heartbeat timeout, release and music resume.
- [ ] Confirm ports 8000 and 8090 are not reachable from another LAN device.

## Status
This repository has not yet been tested on the user's Raspberry Pi 5 or NVIDIA Jetson. Hardware-specific playback and network tests remain mandatory before calling the system complete.
