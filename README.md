# Oh My Goodness - Voice Input Notes

## Install deps
```bash
pip install -r requirements.txt
```

## Mic permissions
- Windows: Settings -> Privacy & security -> Microphone -> enable for desktop apps.
- macOS: System Settings -> Privacy & Security -> Microphone -> allow your terminal/Python.
- Linux: check PulseAudio/PipeWire permissions and that a default input device exists.

## If sounddevice fails
The voice system uses `sounddevice` (PortAudio) for non-blocking capture. If it will not
install on your platform, try the PyAudio fallback:
```bash
pip install pyaudio
```
Then update `voice_input.py` to swap the capture backend to SpeechRecognition's
`Microphone` (PyAudio) or use a local PortAudio build.

## Debug lag
To simulate slow recognition, set `VOICE_SIMULATE_LAG_SECONDS` in `OhmyGoodness_Game.py`.

## Audio cues
The game uses `pygame.mixer` for UI + countdown sounds. If no sound files exist in
`assets/sounds/`, it generates simple tones at runtime.
