"""FastAPI application exposing Google Calendar endpoints."""

from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException, Path
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, HTMLResponse
from pydantic import BaseModel, Field
from google_auth_oauthlib.flow import InstalledAppFlow

from .calendar_service import (
    CalendarCancellationError,
    CalendarService,
    CalendarServiceError,
    MissingAuthToken,  # Ajoutez ceci
)


def create_app() -> FastAPI:
    app = FastAPI(title="Possibl One Meet Backend", version="1.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
        allow_credentials=True,
    )

    # Serve static files (e.g., index.html)
    app.mount("/", StaticFiles(directory=".", html=True), name="static")

    calendar_service = CalendarService()

    class CancelMeetingPayload(BaseModel):
        reason: str | None = Field(default=None, description="Optional cancellation reason")

    def get_service() -> CalendarService:
        return calendar_service

    @app.get("/api/health")
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/meetings/today")
    def get_todays_meetings(service: CalendarService = Depends(get_service)) -> dict[str, object]:
        try:
            events = service.list_todays_events()
        except MissingAuthToken as exc:
            raise HTTPException(status_code=401, detail="Authentication required") from exc
        except CalendarServiceError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        return {"items": events}

    @app.post("/api/meetings/{meeting_id}/cancel")
    def cancel_meeting(
        payload: CancelMeetingPayload,
        meeting_id: str = Path(..., description="Google Calendar event ID"),
        service: CalendarService = Depends(get_service),
    ) -> dict[str, object]:
        try:
            updated_event = service.cancel_event(meeting_id, reason=payload.reason)
        except CalendarCancellationError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        return {"event": updated_event}

    @app.get("/auth")
    def auth():
        """Démarre le flow OAuth Google et sauvegarde le token."""
        import os
        from pathlib import Path
        
        client_secrets_path = Path(settings.client_secret_file)
        token_path = Path(settings.token_file)
        scopes = settings.scopes

        if not client_secrets_path.exists():
            return HTMLResponse("<h2>Erreur : client_secret.json manquant.</h2>", status_code=500)

        flow = InstalledAppFlow.from_client_secrets_file(str(client_secrets_path), scopes)
        # Lance le flow OAuth sur un port local (ex: 8080)
        credentials = flow.run_local_server(port=8080, open_browser=True)
        # Sauvegarde le token
        token_path.write_text(credentials.to_json())
        # Redirige vers la racine (ou affiche un message de succès)
        return RedirectResponse(url="/")

    return app


app = create_app()

