"""Helpers for the Mood Dashboard page (Sprint 5). Frontend only: calls come in from the page."""
import logging

from src.schemas import ServiceError

log = logging.getLogger(__name__)

DEFAULT_DAYS = 30
NO_DATA_TEXT = "No data yet. Send a few messages in the Chat page and your mood will appear here."
ERR_UNEXPECTED = "Something unexpected went wrong. Please try again in a moment."


def call_service(func, *args):
    """Run one backend call. Returns (result, None) or (None, friendly error text). Never raises."""
    try:
        return func(*args), None
    except ServiceError as exc:
        return None, str(exc) or ERR_UNEXPECTED
    except Exception:  # the app must never crash
        log.exception("Unexpected error on the dashboard")
        return None, ERR_UNEXPECTED
