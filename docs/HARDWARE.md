# Hardware setup

## Raspberry Pi 4 audio output

Raspberry Pi 4 has no onboard 3.5 mm analogue audio jack. The Pi 4 includes a 4-pole 3.5 mm AV jack with analogue audio output. You can use that directly with powered speakers or an amplifier. Other options include HDMI audio or a USB DAC. The analogue output is line/headphone level, not a speaker amplifier.

1. Built-in 3.5 mm AV jack — the simplest option for this Pi 4 setup.
2. I2S audio HAT/DAC — connects to the 40-pin GPIO header.
3. HDMI audio extractor — extracts analogue audio from micro-HDMI.

The 3.5 mm output from a USB DAC or line-out HAT is normally line/headphone level. It does not drive passive speakers directly. Use powered/active speakers or connect the output to an amplifier.

## Recommended first build
- Raspberry Pi 4 + adequate power supply.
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
