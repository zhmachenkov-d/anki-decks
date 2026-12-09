"""Notes mapping package."""

from anki_decks.notes.map import build_notes
from anki_decks.notes.model import (
    BACK_TEMPLATE,
    FRONT_TEMPLATE,
    NOTE_FIELDS,
    NOTE_TYPE_NAME,
    NotesBuildResult,
    NotesError,
)

__all__ = [
    "build_notes",
    "NotesError",
    "NotesBuildResult",
    "NOTE_TYPE_NAME",
    "NOTE_FIELDS",
    "FRONT_TEMPLATE",
    "BACK_TEMPLATE",
]
