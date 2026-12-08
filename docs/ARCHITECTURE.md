# Architecture

## Components
1. RSPlayer is the music engine and provides the library, playlists, queue, radio, podcasts and responsive browser UI.
2. Caddy is the only LAN-facing HTTP entry point. It applies HTTP Basic Authentication and proxies the UI to RSPlayer and /api/control/* to the companion service.
3. The control service listens on loopback only. It accepts uploads, manages the Jetson audio lease, starts/stops the receiver and sends RSPlayer commands over its /api/ws WebSocket.
4. The Jetson sender authenticates to the control API, requests a speaker lease, streams audio as MPEG-TS/AAC over UDP, refreshes the lease and releases it on exit.

## Network
- Browser / Jetson control API -> Pi TCP 80 (Caddy, authenticated).
- Caddy -> RSPlayer TCP 8000 (loopback only).
- Caddy -> control service TCP 8090 (loopback only).
- Jetson -> Pi UDP 5004 (audio stream, trusted LAN only).

Use the Pi's hotspot-assigned IP or a DHCP reservation. kidspeakers.local may work if mDNS is enabled, but the IP address is the fallback.

## Takeover state machine
- MUSIC: RSPlayer is the active source.
- TAKEOVER_PENDING: authenticated Jetson request arrives; receiver is started and RSPlayer is paused.
- JETSON: incoming UDP audio is rendered to the PipeWire/PulseAudio default sink. Heartbeats extend a 30-second lease.
- RELEASING: receiver is terminated and RSPlayer is asked to resume.
- TIMEOUT: missing heartbeats expire the lease and trigger the release path.

Only one Jetson lease is active at a time. A second takeover request while a lease is active is rejected.

## Audio path
The receiver uses FFmpeg PulseAudio output (-f pulse default). Configure RSPlayer to use the same PipeWire/PulseAudio default output in its Playback settings. Verify that the Raspberry Pi OS image has a working PipeWire PulseAudio-compatible server before relying on takeover. If the chosen OS image uses ALSA only, the audio output backend must be adapted and tested on that device.

The Jetson sender encodes its input as stereo AAC in an MPEG-TS container and sends it to UDP port 5004. This is a local-network transport, not an internet streaming service.

## Security boundary
RSPlayer's web UI has no login. It must bind to 127.0.0.1; never expose port 8000 directly to Wi-Fi. Caddy protects both the web UI and control endpoints with the shared login. The companion service also binds to loopback. Do not port-forward TCP 80 or UDP 5004 from a router to the public internet.

The requested USER/KIDS credential is weak. It is only a bootstrap value and should be replaced before use. HTTP Basic Authentication is not encrypted on plain HTTP; use only a trusted hotspot/private LAN. For untrusted networks, add TLS and stronger credentials.

## Known limitations
- Single-room, single-active-Jetson design.
- UDP audio is not encrypted or individually authenticated; network trust and the short-lived HTTP lease are the access boundary.
- The Pi's physical audio adapter, PipeWire/PulseAudio device name, and Jetson audio source are hardware/OS-specific and require on-device validation.
- Uploads are provided by the companion service and saved into the configured music directory; a library rescan is requested after upload.
