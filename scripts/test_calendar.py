"""Quick test script — fetch today's Google Calendar events.

Usage:
    cd timecanvas
    python scripts/test_calendar.py
"""

import json
import http.server
import threading
import webbrowser
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlencode, urlparse, parse_qs

import httpx
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]
SCRIPT_DIR = Path(__file__).parent
CREDENTIALS_FILE = SCRIPT_DIR / "google_credentials.json"
TOKEN_FILE = SCRIPT_DIR / "google_token.json"

REDIRECT_URI = "http://localhost:8080/callback"


def load_client_config() -> dict:
    with open(CREDENTIALS_FILE) as f:
        data = json.load(f)
    return data.get("web", data.get("installed", {}))


def get_credentials() -> Credentials:
    """Get valid credentials."""
    # Try loading saved token
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        if creds and creds.valid:
            return creds
        if creds and creds.expired and creds.refresh_token:
            from google.auth.transport.requests import Request
            print("Refreshing expired token...")
            creds.refresh(Request())
            with open(TOKEN_FILE, "w") as f:
                f.write(creds.to_json())
            return creds

    # Need new auth
    config = load_client_config()
    client_id = config["client_id"]
    client_secret = config["client_secret"]

    # Build auth URL (no PKCE for web client)
    params = {
        "client_id": client_id,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent",
    }
    auth_url = f"https://accounts.google.com/o/oauth2/auth?{urlencode(params)}"

    # Start local server to receive callback
    auth_code = None

    class CallbackHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            nonlocal auth_code
            query = parse_qs(urlparse(self.path).query)
            auth_code = query.get("code", [None])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            if auth_code:
                self.wfile.write(b"<h1>Success! You can close this tab.</h1>")
            else:
                error = query.get("error", ["unknown"])[0]
                self.wfile.write(f"<h1>Error: {error}</h1>".encode())

        def log_message(self, format, *args):
            pass  # Suppress logs

    server = http.server.HTTPServer(("localhost", 8080), CallbackHandler)
    thread = threading.Thread(target=server.handle_request)
    thread.start()

    print(f"\nOpening browser...\n")
    print(f"If browser doesn't open, go to:\n{auth_url}\n")
    webbrowser.open(auth_url)

    thread.join(timeout=120)
    server.server_close()

    if not auth_code:
        print("ERROR: Did not receive authorization code.")
        exit(1)

    print("Got authorization code! Exchanging for tokens...")

    # Exchange code for tokens
    token_response = httpx.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "code": auth_code,
            "grant_type": "authorization_code",
            "redirect_uri": REDIRECT_URI,
        },
    )
    token_response.raise_for_status()
    tokens = token_response.json()

    # Build credentials
    creds = Credentials(
        token=tokens["access_token"],
        refresh_token=tokens.get("refresh_token"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=SCOPES,
    )

    # Save
    with open(TOKEN_FILE, "w") as f:
        f.write(creds.to_json())
    print(f"Token saved to {TOKEN_FILE}\n")

    return creds


def main():
    print("=" * 50)
    print("TimeCanvas — Google Calendar API Test")
    print("=" * 50)

    creds = get_credentials()

    service = build("calendar", "v3", credentials=creds)

    now = datetime.now(timezone.utc)
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_day = start_of_day + timedelta(days=1)

    print(f"Fetching events for {start_of_day.date()}...")

    events_result = service.events().list(
        calendarId="primary",
        timeMin=start_of_day.isoformat(),
        timeMax=end_of_day.isoformat(),
        singleEvents=True,
        orderBy="startTime",
    ).execute()

    events = events_result.get("items", [])

    if not events:
        print("\nNo events found for today.")
        return

    print(f"\nFound {len(events)} events:\n")
    for event in events:
        start = event["start"].get("dateTime", event["start"].get("date"))
        summary = event.get("summary", "(No title)")
        visibility = event.get("visibility", "default")

        if "dateTime" in event["start"] and "dateTime" in event["end"]:
            start_dt = datetime.fromisoformat(event["start"]["dateTime"])
            end_dt = datetime.fromisoformat(event["end"]["dateTime"])
            duration = int((end_dt - start_dt).total_seconds() / 60)
            duration_str = f"{duration}min"
        else:
            duration_str = "all-day"

        privacy_flag = " [PRIVATE]" if visibility == "private" else ""
        print(f"  {start[:16]} | {duration_str:>8} | {summary}{privacy_flag}")

    print(f"\n{'=' * 50}")
    print(f"Done! {len(events)} events fetched.")


if __name__ == "__main__":
    main()
