# Contributing to AI Voice Desktop Assistant

Thanks for your interest in contributing! This guide will help you get started.

## Development Setup

### Prerequisites

- Python 3.8 or newer (3.11 / 3.12 recommended)
- Windows 10 or 11 (the `keyboard` library uses Win32 hooks)
- A working microphone
- An [OpenAI API key](https://platform.openai.com/api-keys)
- An [ElevenLabs API key](https://elevenlabs.io/) (optional, only needed for
  text-to-speech features)

### Getting Started

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/ai-voice-desktop-assistant.git
cd ai-voice-desktop-assistant

# Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment
copy .env.example .env
# Edit .env and fill in OPENAI_API_KEY (and optionally ELEVENLABS_API_KEY)

# Run the app
python productivity_app.py
# or double-click run.bat
```

> **Heads up on native dependencies.** `PyAudio` requires PortAudio to be
> available on your system. On Windows you can install a prebuilt wheel with
> `pip install pipwin && pipwin install pyaudio` if the default pip install
> fails. `PyQt6` ships prebuilt wheels for Windows 10/11.

## Project Structure

```
ai-voice-desktop-assistant/
  productivity_app.py       # Entry point (console build)
  productivity_app.pyw      # Entry point (windowed / no-console build)
  config.py                 # Window, audio, and runtime config
  run.bat                   # Windows launcher
  requirements.txt          # Python dependencies
  .env.example              # Sample environment variables
  echo_assist.ico           # App icon
  modules/
    voice_typer.py          # Audio capture, Whisper transcription, UI widget
    style_config.py         # PyQt6 theme / stylesheet tokens
  AGENTS.md                 # Specialist agent architecture
  CLAUDE.md                 # AI-tool-friendly project guide
```

See `CLAUDE.md` and `AGENTS.md` for detailed architecture documentation.

## Making Changes

### Before You Start

1. Check existing [issues](https://github.com/Enterprise-DNA-OS/ai-voice-desktop-assistant/issues) for the feature / bug
2. Open an issue to discuss significant changes before implementing
3. Read `CLAUDE.md` for coding conventions and patterns

### Coding Standards

- **PEP 8** -- use 4-space indentation, snake_case for functions and modules,
  PascalCase for classes
- **Type hints** -- add them to new public functions and methods where it
  clarifies intent
- **Docstrings** -- short triple-quoted summaries on classes and non-trivial
  functions
- **No hardcoded secrets** -- load every credential from environment
  variables via `os.environ.get(...)` or `python-dotenv`
- **No personal paths** -- never hardcode `C:\Users\<yourname>\...` in
  checked-in code
- **Keep modules focused** -- new features that are large enough to warrant
  a class go in their own file under `modules/`

### Key Patterns to Follow

**Environment variables**

```python
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.environ.get("OPENAI_API_KEY")
if not api_key:
    raise RuntimeError("OPENAI_API_KEY is not set")
```

**PyQt6 signal / slot**

Long-running work (audio capture, HTTP calls) runs on a `QThread` subclass
that emits `pyqtSignal` values back to the UI widget. The UI widget connects
those signals to slot methods that update the window. Never touch PyQt
widgets from a background thread.

```python
class VoiceTyperThread(QThread):
    text_ready = pyqtSignal(str)
    audio_level = pyqtSignal(float)
    error_occurred = pyqtSignal(str)

    def run(self) -> None:
        # capture audio, call OpenAI, emit text_ready
        ...
```

**Global hotkey**

The `keyboard` library registers a Win32 hook. Always register hotkeys
inside `setup_global_hotkey` and remove them in `cleanup` to avoid leaks
across reloads.

```python
keyboard.add_hotkey("ctrl+space", self.toggle_recording)
...
keyboard.remove_hotkey("ctrl+space")
```

**OpenAI client**

Create exactly one `openai.OpenAI(api_key=...)` per worker thread and pass
captured audio as a file-like object to `client.audio.transcriptions.create`.

### Verification

Before submitting a PR, run:

```bash
# Syntax check every Python file
python -m py_compile productivity_app.py productivity_app.pyw config.py
python -m py_compile modules/voice_typer.py modules/style_config.py

# Optional: lint with ruff (if you have it installed)
ruff check .

# Optional: run tests (none shipped today, but encouraged)
pytest
```

Every file must compile without syntax errors. If you add tests, make sure
they pass on a clean checkout.

## Pull Request Process

1. **Fork** the repo and create a feature branch
2. **Make your changes** following the coding standards above
3. **Verify** every `.py` file compiles and the app launches locally
4. **Write a clear PR description** explaining what changed and why
5. **Submit** -- maintainers will review within a few days

### PR Title Convention

- `Add: text-to-speech output via ElevenLabs`
- `Fix: crash when no input device is detected`
- `Improve: audio level visualization smoothing`

### What Makes a Good PR

- Focused on one thing (don't mix features with refactors)
- Includes context on why, not just what
- Doesn't break the default `Ctrl+Space` recording flow
- Follows the existing module layout

## Reporting Bugs

Open an issue with:

1. What you expected to happen
2. What actually happened
3. Steps to reproduce
4. Python version, Windows version, and microphone model
5. Screenshots or logs if applicable (redact any API keys first)

## Feature Requests

Open an issue describing:

1. The problem you're trying to solve
2. Your proposed solution
3. Alternatives you've considered

## AI-Assisted Development

AI-assisted development is welcome and encouraged. Many contributors use
tools like:

- **Claude Code** -- the project includes agent definitions in `AGENTS.md`
- **Cursor** / **Copilot** -- great for working within established patterns
- Any other AI coding tool

When submitting AI-assisted PRs, please review the generated code for
correctness and ensure it follows the project's conventions.

## Code of Conduct

Be respectful. We're all here to build something great. Harassment,
discrimination, and toxic behavior will not be tolerated.

## License

By contributing, you agree that your contributions will be licensed under the
MIT License.
