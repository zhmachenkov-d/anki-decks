"""Notes mapping package."""

from anki_decks.notes.map import build_notes
from anki_decks.notes.model import (
    CARD_TEMPLATES,
    NOTE_FIELDS,
    NOTE_TYPE_NAME,
    PRODUCTION_BACK_TEMPLATE,
    PRODUCTION_FRONT_TEMPLATE,
    PRODUCTION_TEMPLATE_NAME,
    RECOGNITION_BACK_TEMPLATE,
    RECOGNITION_FRONT_TEMPLATE,
    RECOGNITION_TEMPLATE_NAME,
    NotesBuildResult,
    NotesError,
)

__all__ = [
    "build_notes",
    "NotesError",
    "NotesBuildResult",
    "NOTE_TYPE_NAME",
    "NOTE_FIELDS",
    "RECOGNITION_TEMPLATE_NAME",
    "RECOGNITION_FRONT_TEMPLATE",
    "RECOGNITION_BACK_TEMPLATE",
    "PRODUCTION_TEMPLATE_NAME",
    "PRODUCTION_FRONT_TEMPLATE",
    "PRODUCTION_BACK_TEMPLATE",
    "CARD_TEMPLATES",
]
