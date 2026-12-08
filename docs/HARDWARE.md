# Hardware setup

## Raspberry Pi 5 audio output

Raspberry Pi 5 has no onboard 3.5 mm analogue audio jack. Choose one output path:

1. USB audio adapter/DAC with 3.5 mm output — simplest and usually inexpensive.
2. I2S audio HAT/DAC — connects to the 40-pin GPIO header.
3. HDMI audio extractor — extracts analogue audio from micro-HDMI.

The 3.5 mm output from a USB DAC or line-out HAT is normally line/headphone level. It does not drive passive speakers directly. Use powered/active speakers or connect the output to an amplifier.

## Recommended first build
- Raspberry Pi 5 + adequate power supply.
- Raspberry Pi OS 64-bit.
- USB audio adapter with 3.5 mm stereo output.
- Powered speakers with 3.5 mm AUX input (or a separate amplifier).
- Phone hotspot shared by Pi and Jetson.

## Verify the output

Run:

    aplay -l
    pactl info
    pactl list short sinks

Play a low-volume test tone or known audio file before connecting speakers at normal volume. Select the correct default output sink and confirm RSPlayer and FFmpeg both use it.

Start with low volume. Never connect a line-level output directly to passive speaker terminals.
