"""Voice-note transcription for intake.

The transcription path is best effort: if no transcriber is installed the audio is
recorded as unavailable and intake runs on the raw text instead, so a missing
Whisper never blocks a run.
"""

from __future__ import annotations

import sys

__all__ = ["transcribe_audio"]


def transcribe_audio(path: str) -> str | None:
    """Return the transcript of an audio file, or None when it cannot be done."""
    try:
        from whisper import load_model  # type: ignore[import-not-found]
    except Exception as exc:  # noqa: BLE001 - a missing transcriber is not a crash
        return _unavailable(f"no transcriber installed ({exc})")

    try:
        model = load_model("small")
        return model.transcribe(path)["text"].strip() or None
    except Exception as exc:  # noqa: BLE001 - degrades to the raw text, never raises
        return _unavailable(f"transcription failed ({exc})")


def _unavailable(reason: str) -> str | None:
    """Record why transcription was skipped and degrade to no transcript."""
    print(f"note: audio {reason}; intake will run on the raw text", file=sys.stderr)
    return None