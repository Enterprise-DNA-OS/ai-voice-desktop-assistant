# Agent Coordination Protocol

This file defines the specialist agent architecture for AI Voice Desktop
Assistant. Each agent owns a specific domain of the codebase. When using
AI tools like Claude Code, invoke the right agent for the task at hand.

## Agent Roster

| Agent | Domain | Key Files |
|---|---|---|
| `audio-capture` | PyAudio input, device enumeration, WAV buffering | `modules/voice_typer.py` (`VoiceTyperThread`) |
| `transcription` | OpenAI Whisper / `gpt-4o-mini-transcribe` calls, request shape, error mapping | `modules/voice_typer.py` (`VoiceTyperThread.run`) |
| `ui-widget` | PyQt6 widget, layout, signal/slot wiring, settings panel | `modules/voice_typer.py` (`VoiceTyperWidget`), `productivity_app.py`, `productivity_app.pyw` |
| `theme` | Dark-theme stylesheet tokens, fonts, colours | `modules/style_config.py` |
| `config-runtime` | Environment variable loading, window sizing, device defaults | `config.py`, `.env.example` |
| `packaging` | Requirements, launcher script, app icon, windowed vs console builds | `requirements.txt`, `run.bat`, `echo_assist.ico`, `productivity_app.pyw` |

## Ownership Boundaries

Each agent **owns** a set of files (exclusive write) and **reads** other
files for context. When crossing boundaries, coordinate through the shared
contract points below.

### Owned vs Read-Only

| Agent | Owns | Read-Only |
|---|---|---|
| `audio-capture` | `VoiceTyperThread` audio loop and PyAudio setup | `config.py` (device index + preferred name) |
| `transcription` | `VoiceTyperThread.run` OpenAI block and response handling | `config.py`, `.env.example` |
| `ui-widget` | `VoiceTyperWidget`, `productivity_app.py`, `productivity_app.pyw` | `modules/style_config.py` |
| `theme` | `modules/style_config.py` | Nothing (cross-cutting read target) |
| `config-runtime` | `config.py`, `.env.example` | Nothing writable, read by every module |
| `packaging` | `requirements.txt`, `run.bat`, `echo_assist.ico` | `productivity_app.py`, `productivity_app.pyw` |

### Shared Contract Points

Changes to these files require coordination across multiple agents:

- **`config.py`** -- runtime tunables. Every module reads from it; owned by
  `config-runtime`.
- **`.env.example`** -- documents the env vars the app expects. Any new
  secret must be added here first.
- **`modules/voice_typer.py` signals** -- `text_ready`, `audio_level`,
  `error_occurred`, `transcribing_status`. The UI widget connects to these
  in `__init__`; renaming or reordering any of them is a breaking change.
- **`requirements.txt`** -- shared dependency list. Any new import must land
  here in the same PR.

## Feature Implementation Checklist

When adding a new feature, work through these domains in order:

1. **`config-runtime`** -- if the feature needs a new env var or tunable,
   add it to `config.py` and `.env.example` first.
2. **`audio-capture`** -- if the feature changes how audio is recorded
   (sample rate, channels, device logic), touch `VoiceTyperThread` audio
   loop.
3. **`transcription`** -- if the feature calls OpenAI differently (new
   model, streaming response, new endpoint), update the OpenAI block.
4. **`ui-widget`** -- wire new signals into the widget and add UI controls
   (buttons, checkboxes, combo boxes).
5. **`theme`** -- if new UI elements need styling, add tokens and a new
   stylesheet entry in `style_config.py`.
6. **`packaging`** -- if the feature needs a new dependency or launcher
   tweak, update `requirements.txt` and `run.bat`.

## Coordination Patterns

### Adding a New Microphone Option

1. `config-runtime` adds the env var to `config.py` and `.env.example`
2. `audio-capture` reads the new config value inside the device enumeration
   loop
3. `ui-widget` optionally surfaces the setting in the settings panel

### Adding a Text-to-Speech Flow

1. `config-runtime` makes sure `ELEVENLABS_API_KEY` and `AGENT_ID` are in
   `.env.example`
2. Add a new file `modules/tts.py` owned by a new `tts` agent (see below)
3. `transcription` emits a new signal (for example `speech_ready`) that the
   TTS module connects to
4. `ui-widget` adds a toggle so users can opt into TTS playback
5. `packaging` adds the `elevenlabs` package to `requirements.txt`

### Refactoring the Window Chrome

1. `ui-widget` updates the layout in `productivity_app.py` /
   `productivity_app.pyw`
2. `theme` updates the relevant stylesheet tokens in `style_config.py`
3. Both agents coordinate so the console and windowed entry points stay in
   sync (they currently duplicate the window setup on purpose, for clarity)

## Communication Pattern

Agents don't talk directly. They communicate through:

- **`config.py`** -- the runtime contract
- **PyQt6 signals** -- the async contract between the worker thread and the
  UI
- **`requirements.txt`** -- the dependency contract
- **This file** -- when changing ownership or adding new agents

## New Agent Definition Process

If you need a new agent domain, open an issue describing:

1. What files would the agent own?
2. What files would it read?
3. What contract points does it touch (signals, config keys, env vars)?
4. How does it coordinate with existing agents?

Common candidates for future agents:

- **`tts`** -- owns a new `modules/tts.py` that consumes text signals and
  streams ElevenLabs audio to the default output device
- **`chat`** -- owns a new `modules/chat.py` that sends transcribed text to
  GPT and streams a response back to a chat panel
- **`screenshot`** -- owns a new `modules/screenshot.py` that captures the
  screen, sends it to a vision model, and feeds the result back to chat
- **`hotkey-manager`** -- centralises `keyboard` hooks so every feature
  registers through one place
