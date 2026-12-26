"""Read-only Gmail API client for a single user's local desktop."""
from __future__ import annotations

import base64
import os
from pathlib import Path
from typing import Iterator

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
DEFAULT_QUERY = "from:me to:me subject:JOB has:attachment newer_than:30d"


def connect(client_json: Path, token_json: Path):
    """Authorize once in the user's browser; refresh the token on later runs."""
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if token_json.exists():
        creds = Credentials.from_authorized_user_file(str(token_json), SCOPES)
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError:
            creds = None
    if not creds or not creds.valid or not creds.has_scopes(SCOPES):
        flow = InstalledAppFlow.from_client_secrets_file(str(client_json), SCOPES)
        creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    token_json.parent.mkdir(parents=True, exist_ok=True)
    # Save the user's refresh token privately, even with a permissive umask.
    fd = os.open(token_json, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            fd = -1
            handle.write(creds.to_json())
    finally:
        if fd != -1:
            os.close(fd)
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def iter_messages(service, query: str = DEFAULT_QUERY) -> Iterator[dict]:
    """Paginate matching messages and fetch MIME trees without modifying mail."""
    api = service.users().messages()
    page_token = None
    while True:
        page = api.list(
            userId="me", q=query, pageToken=page_token, maxResults=100
        ).execute(num_retries=3)
        for item in page.get("messages", []):
            yield api.get(userId="me", id=item["id"], format="full").execute(num_retries=3)
        page_token = page.get("nextPageToken")
        if not page_token:
            break


def mime_parts(part: dict) -> Iterator[dict]:
    """Recursively handle multipart/mixed and multipart/alternative."""
    yield part
    for child in part.get("parts", []):
        yield from mime_parts(child)


def header(part: dict, name: str) -> str:
    return next(
        (h["value"] for h in part.get("headers", []) if h["name"].lower() == name.lower()),
        "",
    )


def decode_data(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def read_part(service, message_id: str, part: dict) -> bytes:
    body = part.get("body", {})
    if body.get("attachmentId"):
        body = service.users().messages().attachments().get(
            userId="me", messageId=message_id, id=body["attachmentId"]
        ).execute(num_retries=3)
    return decode_data(body.get("data", ""))


def iter_images(service, message: dict) -> Iterator[tuple[str, bytes]]:
    supported = {"image/png", "image/jpeg", "image/webp", "image/tiff", "image/bmp"}
    for part in mime_parts(message.get("payload", {})):
        mime = part.get("mimeType", "").lower()
        filename = part.get("filename", "")
        if mime not in supported or not filename:
            continue
        # A named screenshot can be sent inline or as a MIME attachment.
        data = read_part(service, message["id"], part)
        if data:
            yield filename, data
