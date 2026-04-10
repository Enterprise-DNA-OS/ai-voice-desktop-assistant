# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in AI Voice Desktop Assistant, please report it responsibly. **Do not open a public GitHub issue for security vulnerabilities.**

### How to Report

Email us at **hello@enterprisedna.co** with:

1. A description of the vulnerability
2. Steps to reproduce the issue
3. The potential impact
4. Any suggested fixes (optional)

### What to Expect

- **Acknowledgment** within 48 hours of your report
- **Status update** within 7 days with our assessment
- **Resolution timeline** communicated once we've triaged the issue
- **Credit** in the release notes (unless you prefer to remain anonymous)

### Scope

The following are in scope:

- Leakage of API keys (OpenAI, ElevenLabs) through logs, crash dumps, or UI
- Local privilege escalation through the global hotkey hook
- Insecure handling of recorded audio files (`voice_record.wav`) on disk
- Arbitrary code execution via crafted prompts or responses
- Insecure default configurations shipped in the repo
- Prompt injection that causes the assistant to exfiltrate secrets

### Out of Scope

- Vulnerabilities in third-party dependencies such as PyQt6, PyAudio, or the
  OpenAI SDK (report these upstream)
- Issues requiring physical access to the user's machine
- Social engineering attacks
- Denial of service caused by oversized audio input on extremely constrained
  hardware

## Security Best Practices for Users and Self-Hosters

- Never commit `.env` or any file containing API keys to version control.
  The included `.gitignore` already blocks `.env`.
- Keep `OPENAI_API_KEY` and `ELEVENLABS_API_KEY` out of source files. Load
  them with `os.environ.get(...)` or `python-dotenv`.
- Do not log full prompts, transcripts, or responses in production builds.
  If you enable debug logging, redact any user-supplied text before writing
  to `echo_assist.log` or any other log file.
- Delete `voice_record.wav` after transcription. The default code path
  already does this on success; verify that behaviour if you fork the audio
  pipeline.
- Only install Python packages from `requirements.txt` into an isolated
  virtual environment (`python -m venv .venv`).
- Treat the global `Ctrl+Space` hotkey as powerful: the `keyboard` library
  hooks the Win32 input stream and can capture text from any focused window.
  Do not run the app as Administrator unless you trust all code in your
  virtual environment.
- Rotate any API key that has been pasted into a screenshot, chat log, or
  support ticket.

## Supported Versions

| Version | Supported |
|---------|-----------|
| Latest  | Yes       |
| Older   | No        |

We only provide security fixes for the latest release.
