"""Utility script that runs the OAuth flow and stores user credentials."""

from __future__ import annotations

from .calendar_service import CalendarService, CalendarServiceError


def main() -> None:
    try:
        service = CalendarService()
        # Accessing the service property forces credential creation/refresh.
        _ = service.service
        print("OAuth credentials stored successfully.")
    except CalendarServiceError as exc:
        raise SystemExit(f"Failed to complete OAuth setup: {exc}")


if __name__ == "__main__":
    main()

