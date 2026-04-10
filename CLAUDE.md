# CLAUDE.md -- Project Guide for AI Tools

This file is the source of truth for AI coding tools (Claude Code, Cursor,
GitHub Copilot) working on AI Voice Desktop Assistant. It captures project
conventions, architecture decisions, and common patterns so AI tools can
produce code that fits.

## Project Overview

**AI Voice Desktop Assistant** is a Python + PyQt6 desktop app for
Windows. It captures microphone audio on a global `Ctrl+Space` hotkey,
transcribes it with OpenAI's Whisper (`gpt-4o-mini-transcribe`), and types
the resulting text into whichever window has focus. The UI is a small,
frameless, always-on-top widget with a record button and a live audio-level
visualisation.

This is the open-source mirror of **Echo Assist**, originally released by
Omni Intelligence.

### Tech Stack

- **Language**: Python 3.8+
- **UI**: PyQt6 (Qt 6)
- **Audio capture**: PyAudio (PortAudio bindings)
- **Audio math**: NumPy
- **Transcription**: OpenAI `gpt-4o-mini-transcribe` via the `openai` SDK
- **Global hotkey**: `keyboard` (Win32 hook, Windows-only)
- **Config loader**: `python-dotenv`
- **OS**: Windows 10 / 11 only (the `keyboard` library requires Win32)

## Agent Team Quick Reference

See [AGENTS.md](AGENTS.md) for the full agent specification. TL;DR:

| Task type | Agent |
|---|---|
| PyAudio input loop, device enumeration | `audio-capture` |
| OpenAI transcription call, model choice, error handling | `transcription` |
| PyQt6 widgets, layouts, signals, slots | `ui-widget` |
| Colours, fonts, stylesheets | `theme` |
| Env vars, runtime tunables | `config-runtime` |
| Requirements, launcher, icon | `packaging` |

## When Tasks Span Multiple Agents

Order of operations: **config -> audio -> transcription -> ui -> theme ->
packaging**.

Example: adding a new "send transcribed text to GPT for a quick reply"
feature.

1. `config-runtime` adds `CHAT_MODEL=gpt-4o-mini` to `.env.example`
2. Create a new `modules/chat.py` with a `ChatThread(QThread)` that reads
   the key from env
3. `ui-widget` adds a checkbox in the settings panel to opt into chat
   replies and connects `text_ready` from the voice thread to the new chat
   thread
4. `theme` adds any new stylesheet tokens (for example a chat output bubble)
5. `packaging` updates `requirements.txt` if a new package is needed

## Shared Conventions

### Module Layout

- Each feature that owns a `QThread` or a PyQt6 widget lives in its own file
  under `modules/`
- `modules/__init__.py` does not exist on purpose -- import directly as
  `from modules.voice_typer import VoiceTyperWidget`
- Top-level entry points are `productivity_app.py` (console build) and
  `productivity_app.pyw` (windowed / no-console build). They intentionally
  duplicate a small amount of window setup for clarity

### PEP 8 and Type Hints

- Use 4-space indentation, `snake_case` for functions and modules,
  `PascalCase` for classes
- Add type hints on new public functions and methods. Existing code has
  sparse hints; adding them as you touch files is welcome
- Docstrings are short triple-quoted summaries on classes and non-trivial
  functions. Keep them factual, no marketing voice

### Environment Variables

Use `python-dotenv` to load `.env` at import time and read with
`os.environ.get(...)`:

```python
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.environ.get("OPENAI_API_KEY")
if not api_key:
    raise RuntimeError("OPENAI_API_KEY not found in environment variables")
```

Every env var the app consumes must be listed in `.env.example` with a
placeholder value, never a real key.

### OpenAI Client Usage

Create a fresh `OpenAI(api_key=...)` inside each worker thread.
`openai.OpenAI` is cheap to instantiate and not thread-safe across all
endpoints.

```python
from openai import OpenAI

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

with open("voice_record.wav", "rb") as audio_file:
    transcription = client.audio.transcriptions.create(
        model="gpt-4o-mini-transcribe",
        file=audio_file,
        response_format="text",
    )
```

- The default transcription model is `gpt-4o-mini-transcribe`. Change it in
  one place (`VoiceTyperThread.run`) if you need a different model.
- Never call OpenAI from the UI thread. Always go through a `QThread`.

### PyQt6 Threading Pattern

Long-running work (audio capture, HTTP calls) runs on a `QThread` subclass
that declares `pyqtSignal` attributes for every piece of information the UI
needs to react to. The UI widget connects signals to slot methods in
`__init__`.

```python
from PyQt6.QtCore import QThread, pyqtSignal

class VoiceTyperThread(QThread):
    text_ready = pyqtSignal(str)
    audio_level = pyqtSignal(float)
    error_occurred = pyqtSignal(str)
    transcribing_status = pyqtSignal(str)

    def run(self) -> None:
        # capture audio, call OpenAI, emit text_ready
        ...

# In the widget
self.recorder_thread = VoiceTyperThread(self.selected_input_device)
self.recorder_thread.text_ready.connect(self.handle_text)
self.recorder_thread.error_occurred.connect(self.handle_error)
self.recorder_thread.audio_level.connect(self.update_audio_level)
self.recorder_thread.transcribing_status.connect(self.update_status)
self.recorder_thread.start()
```

**Never touch a PyQt widget from a background thread.** Always emit a
signal and let the slot (running on the UI thread) update the widget.

### Global Hotkey Pattern

The `keyboard` library registers a Win32 input hook. Always register
hotkeys inside `setup_global_hotkey` during widget construction and remove
them in `cleanup`:

```python
import keyboard

def setup_global_hotkey(self) -> None:
    keyboard.add_hotkey("ctrl+space", self.toggle_recording)
    keyboard.add_hotkey("ctrl+q", self.close_app)

def cleanup(self) -> None:
    try:
        keyboard.remove_hotkey("ctrl+space")
        keyboard.remove_hotkey("ctrl+q")
    except Exception:
        pass
```

Hotkeys are process-global. Registering the same hotkey twice will cause
double-fires. If you reload the widget, always clean up first.

### Audio Capture Pattern

PyAudio is opened with these parameters for Whisper:

```python
import pyaudio

audio = pyaudio.PyAudio()
stream = audio.open(
    rate=16000,
    format=pyaudio.paInt16,
    channels=1,
    input=True,
    frames_per_buffer=512,
    input_device_index=self.input_device_index,
)
```

- 16 kHz mono 16-bit PCM is the sweet spot for Whisper
- Read in 512-frame chunks and emit an `audio_level` signal for the UI
- Always wrap `stream.close()` and `audio.terminate()` in `try/except` in a
  `finally` block. PyAudio will leak file handles if you skip this.

### Device Enumeration

```python
audio = pyaudio.PyAudio()
try:
    for i in range(audio.get_device_count()):
        info = audio.get_device_info_by_index(i)
        if info["maxInputChannels"] > 0:
            name = info["name"]
            # append to combo box
finally:
    audio.terminate()
```

Auto-select a preferred device via `PREFERRED_MIC_NAME` (substring match,
case-insensitive). Never hardcode a personal device name.

### Styling

All PyQt stylesheets come from `modules/style_config.ThemeConfig`. The
widget asks for tokens with `theme.get_styles()` and applies them via
`setStyleSheet`. Do not inline stylesheets in widget code; add a new entry
to `ThemeConfig.get_styles` instead.

### File Naming

- Modules: `snake_case.py` under `modules/`
- Top-level entry points: `productivity_app.py` (console) and
  `productivity_app.pyw` (windowed)
- Config: `config.py` at the repo root
- New features should live in `modules/<feature>.py`

## Environment Variables

Loaded at import time via `python-dotenv`. Every variable the app reads
must be documented in `.env.example`.

```bash
# Required
OPENAI_API_KEY=your-openai-api-key

# Optional
ELEVENLABS_API_KEY=your-elevenlabs-api-key
AGENT_ID=your-agent-id

# Optional runtime tunables (also configurable in config.py)
DEFAULT_INPUT_DEVICE_INDEX=0
PREFERRED_MIC_NAME=

# Fixes OpenMP duplicate-init crash on some Windows machines
KMP_DUPLICATE_LIB_OK=TRUE
```

**Never commit a real `.env` file.** The included `.gitignore` already
blocks it.

## Project Structure Quick Reference

```
ai-voice-desktop-assistant/
  AGENTS.md                 # Agent specification
  CLAUDE.md                 # This file
  CONTRIBUTING.md           # Contributor guide
  SECURITY.md               # Security policy
  LICENSE                   # MIT
  README.md                 # Public project README
  .env.example              # Sample environment variables
  .gitignore
  requirements.txt
  productivity_app.py       # Console entry point
  productivity_app.pyw      # Windowed entry point (no console)
  run.bat                   # Windows launcher
  echo_assist.ico           # App icon
  config.py                 # Runtime tunables
  modules/
    voice_typer.py          # Audio capture + Whisper + widget
    style_config.py         # Theme tokens
```

## Common Tasks

### Running the App

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# Edit .env with your OPENAI_API_KEY
python productivity_app.py
```

### Syntax-Checking Every File

```bash
python -m py_compile productivity_app.py productivity_app.pyw config.py
python -m py_compile modules/voice_typer.py modules/style_config.py
```

### Adding a New Dependency

1. `pip install <package>` in your virtualenv
2. Add a pinned minimum version to `requirements.txt`
3. Import it from the module that needs it, never at the top of
   `productivity_app.py` unless it is globally required

### Changing the Transcription Model

Edit `VoiceTyperThread.run` in `modules/voice_typer.py` and update the
`model="gpt-4o-mini-transcribe"` argument. There is exactly one call site.

### Deploying

There is nothing to deploy. This is a local desktop app. Users install from
`requirements.txt` and run `python productivity_app.py` or double-click
`run.bat`.

## Things Not To Do

- Do not put API keys in `config.py` or any module. Use `os.environ.get`.
- Do not call `OpenAI` from the UI thread.
- Do not touch PyQt widgets from a `QThread`. Emit a signal instead.
- Do not hardcode personal paths (`C:\Users\<yourname>\...`).
- Do not hardcode a specific microphone model. Use `PREFERRED_MIC_NAME`.
- Do not register the same `keyboard.add_hotkey` twice without removing
  the previous one.
- Do not commit `.env`, `voice_record.wav`, `echo_assist.log`, or
  `__pycache__/`. The `.gitignore` already blocks these.
- Do not introduce new UI frameworks (Tkinter, wxPython, PySide). Stick
  with PyQt6.
- Do not add Linux- or macOS-specific code without guarding it. The
  `keyboard` library only works on Windows.

## Branding

This project is an open-source release by **Enterprise DNA**. Keep the
branding in:

- README header and footer
- `LICENSE` copyright line
- `SECURITY.md` contact address

The app is MIT-licensed. Forks and derivatives are welcome and don't need
to keep the branding.
