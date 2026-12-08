# NVIDIA Jetson audio sender

The Jetson must be on the same private Wi-Fi/hotspot as the Pi.

The sender workflow is:
1. POST an authenticated request to /api/control/takeover.
2. Start FFmpeg and send stereo AAC/MPEG-TS to PI_IP:5004/UDP.
3. POST /api/control/heartbeat every 10 seconds.
4. On exit, stop FFmpeg and POST /api/control/release.

The server lease expires after 30 seconds without a heartbeat.

## Example FFmpeg transport

For an audio file:

    ffmpeg -re -i input.wav -vn -ac 2 -ar 48000 -c:a aac -b:a 192k -f mpegts 'udp://PI_IP:5004?pkt_size=1316'

For a PulseAudio/PipeWire source on the Jetson, use the appropriate FFmpeg input device and input name instead of -i input.wav. The exact source depends on the Jetson OS and the project producing audio.

## Project integration

For generated audio, the project can either:
- write audio to a virtual/ALSA/PulseAudio device and let FFmpeg capture that device; or
- pipe PCM samples to FFmpeg using pipe:0 with an explicit input format, sample rate and channel count.

Always release the lease on normal shutdown; the server-side timeout handles crashes.
