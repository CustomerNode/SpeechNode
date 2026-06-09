"""
SpeechNode — local, codebase-aware, real-time voice input.

A small, host-agnostic package. The core is import-light (no hard ASR dependency):
it installs ``faster-whisper`` into its own isolated virtualenv on first enable, so a
host app's base install is never weighed down.

    speechnode.engine       — model lifecycle, install/syscheck, transcription
    speechnode.knowledge    — Codebase Knowledge Layer (vocabulary -> bias prompt)
    speechnode.postprocess  — disfluency / restart cleanup + term correction
    speechnode.flask        — one-line Flask integration hook (register_speechnode)

Frontend assets live in ``web/`` (speechnode.js, speechnode.css) and are served by
the host. See docs/INTEGRATION.md.
"""

import os as _os

from . import engine, knowledge, postprocess  # noqa: F401

__version__ = "0.1.0"


def web_dir() -> str:
    """Absolute path to the bundled frontend assets (speechnode.js, speechnode.css).
    A host serves these as static files. Works for both pip-installed and editable."""
    return _os.path.join(_os.path.dirname(__file__), "web")


__all__ = ["engine", "knowledge", "postprocess", "web_dir", "__version__"]
