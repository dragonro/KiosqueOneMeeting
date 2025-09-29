# Possibl One Meet Backend

Python backend that surfaces a thin REST wrapper over the Google Calendar API for the Possibl One Meet UI.

## Prerequisites

- Python 3.11+
- A Google Workspace user with access to the target calendar
- OAuth client configuration in `client_secret.json` (already provided)

## Setup

1. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Run the one-time OAuth consent flow to generate `token.json`:

   ```bash
   python -m backend.auth_setup
   ```

   This opens a browser so you can grant the required Calendar scope. The resulting credentials are stored in `token.json` (path overridable via `POSSIBL_TOKEN_FILE`).

3. Start the API server:

   ```bash
   uvicorn backend.app:app --reload
   ```

   The UI expects these REST endpoints:

   - `GET /api/meetings/today`
   - `POST /api/meetings/{meeting_id}/cancel`

## Configuration

Environment variables:

- `POSSIBL_CLIENT_SECRET`: alternate path to `client_secret.json`.
- `POSSIBL_TOKEN_FILE`: alternate path to persist OAuth tokens.
- `POSSIBL_CALENDAR_ID`: explicit calendar ID instead of the authenticated user's primary calendar.

## Front-End Integration

The `index.html` page already wires the Refresh, Join, and Cancel flows to the endpoints above. Serve it alongside the API (for example, with a static file server or by extending the FastAPI app).

