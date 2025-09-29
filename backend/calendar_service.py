"""Google Calendar integration helpers."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .config import settings


class CalendarServiceError(RuntimeError):
    """Base exception for calendar service issues."""


class CalendarCancellationError(CalendarServiceError):
    """Raised when an event cancellation fails."""


class MissingAuthToken(CalendarServiceError):
    """Raised when no token is present and authentication is required."""


class CalendarService:
    """High-level wrapper around the Google Calendar API."""

    def __init__(self, *, scopes: tuple[str, ...] | None = None) -> None:
        self._scopes = scopes or settings.scopes
        self._service = None

    @property
    def service(self):
        """Instantiate the Google Calendar SDK client lazily."""

        if self._service is None:
            credentials = self._load_credentials()
            self._service = build("calendar", "v3", credentials=credentials, cache_discovery=False)
        return self._service

    def _load_credentials(self) -> Credentials:
        token_path = Path(settings.token_file)
        client_secrets_path = Path(settings.client_secret_file)

        if not client_secrets_path.exists():
            raise CalendarServiceError(
                f"Client secrets file not found at {client_secrets_path}. Set POSSIBL_CLIENT_SECRET if needed."
            )

        credentials: Credentials | None = None
        if token_path.exists():
            credentials = Credentials.from_authorized_user_file(str(token_path), self._scopes)
        else:
            # No token: raise explicit error
            raise MissingAuthToken("No token found. User authentication required.")

        if credentials and credentials.valid:
            return credentials

        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
            token_path.write_text(credentials.to_json())
            return credentials

        # If we reach here, token is invalid or can't be refreshed
        raise MissingAuthToken("Token invalid or expired. User authentication required.")

    def list_todays_events(self, *, timezone: dt.tzinfo | None = None) -> list[dict[str, Any]]:
        """Return today's events for the configured calendar."""

        now = dt.datetime.now(timezone or dt.datetime.now().astimezone().tzinfo)
        start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day + dt.timedelta(days=1)

        time_min = start_of_day.isoformat()
        time_max = end_of_day.isoformat()

        calendar_id = settings.calendar_id or "primary"

        try:
            events_call = (
                self.service.events()
                .list(
                    calendarId=calendar_id,
                    timeMin=time_min,
                    timeMax=time_max,
                    singleEvents=True,
                    orderBy="startTime",
                    showDeleted=True,
                    conferenceDataVersion=1,
                    maxResults=50,
                )
            )
            result = events_call.execute()
        except HttpError as exc:
            raise CalendarServiceError(f"Failed to fetch events: {exc}") from exc

        events = result.get("items", [])

        # Normalize cancellation reason storage for front-end consumption
        for event in events:
            private_props = event.setdefault("extendedProperties", {}).setdefault("private", {})
            reason = private_props.get("possiblCancellationReason")
            if reason:
                event.setdefault("possibl", {})["cancellationReason"] = reason

        return events

    def cancel_event(self, event_id: str, *, reason: str | None = None) -> dict[str, Any]:
        """Cancel an event and attach an optional reason."""

        calendar_id = settings.calendar_id or "primary"
        try:
            existing_event = (
                self.service.events()
                .get(calendarId=calendar_id, eventId=event_id, conferenceDataVersion=1)
                .execute()
            )
        except HttpError as exc:
            raise CalendarCancellationError(
                f"Unable to load event {event_id} before cancellation: {exc}"
            ) from exc

        body: dict[str, Any] = {"status": "cancelled"}

        if reason:
            private_props = existing_event.get("extendedProperties", {}).get("private", {})
            private_props = dict(private_props)  # copy to avoid mutating cached dict
            private_props["possiblCancellationReason"] = reason
            body["extendedProperties"] = {"private": private_props}

            existing_description = existing_event.get("description") or ""
            timestamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            annotation = f"Cancellation reason ({timestamp}): {reason.strip()}"
            if existing_description:
                merged_description = f"{existing_description}\n\n{annotation}"
            else:
                merged_description = annotation
            body["description"] = merged_description

        try:
            updated_event = (
                self.service.events()
                .patch(
                    calendarId=calendar_id,
                    eventId=event_id,
                    body=body,
                    sendUpdates="all",
                    conferenceDataVersion=1,
                )
                .execute()
            )
        except HttpError as exc:
            raise CalendarCancellationError(f"Failed to cancel event {event_id}: {exc}") from exc

        return updated_event


def dump_event(event: dict[str, Any]) -> str:
    """Utility for debugging event payloads."""

    return json.dumps(event, indent=2, sort_keys=True, default=str)
