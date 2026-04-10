"""
Configuration settings for AI Voice Desktop Assistant.
"""

import os

# Window settings
WINDOW_MIN_WIDTH = 300
WINDOW_MIN_HEIGHT = 300
WINDOW_DEFAULT_WIDTH = 300
WINDOW_DEFAULT_HEIGHT = 300

# Resource cleanup settings
CLEANUP_INTERVAL_MS = 30000  # 30 seconds

# Default audio device index
# Override with the env var DEFAULT_INPUT_DEVICE_INDEX if your preferred mic
# is not the system default.
DEFAULT_INPUT_DEVICE_INDEX = int(os.environ.get("DEFAULT_INPUT_DEVICE_INDEX", "0"))

# Optional substring used to auto-select a preferred microphone at startup.
# Example: set PREFERRED_MIC_NAME=blue yeti to auto-select the first input
# device whose name contains "blue yeti" (case-insensitive).
PREFERRED_MIC_NAME = os.environ.get("PREFERRED_MIC_NAME", "")

# Optional ElevenLabs conversational agent id, loaded from env
AGENT_ID = os.environ.get("AGENT_ID", "")

# UI settings
TOP_BAR_HEIGHT = 20
CLOSE_BUTTON_SIZE = 15
CLOSE_BUTTON_FONT_SIZE = 14
