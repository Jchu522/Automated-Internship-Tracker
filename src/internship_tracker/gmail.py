import base64
from datetime import datetime
from email.utils import parsedate_to_datetime
from html import unescape
import re

from googleapiclient.discovery import build

from .models import Email


QUERIES = [
    '{"thank you for applying" "application received" "application submitted" '
    '"we received your application"}',
    '{intern internship} {application applied candidate}',
    '{"assessment invitation" "invited to interview" rejection '
    '"not moving forward" "application status"} {intern internship application}',
]


def search(creds, after: str) -> list[Email]:
    service = build("gmail", "v1", credentials=creds)
    found: dict[str, Email] = {}
    gmail_after = after.replace("-", "/")
    for fragment in QUERIES:
        query = f"after:{gmail_after} -in:spam -in:trash {fragment}"
        token = None
        while True:
            result = service.users().messages().list(
                userId="me", q=query, maxResults=500, pageToken=token
            ).execute()
            for item in result.get("messages", []):
                if item["id"] not in found:
                    found[item["id"]] = _get_message(service, item["id"])
            token = result.get("nextPageToken")
            if not token:
                break
    return sorted(found.values(), key=lambda email: email.sent_at)


def _get_message(service, message_id: str) -> Email:
    message = service.users().messages().get(
        userId="me", id=message_id, format="full"
    ).execute()
    headers = {
        h["name"].lower(): h["value"] for h in message["payload"].get("headers", [])
    }
    timestamp = datetime.fromtimestamp(int(message["internalDate"]) / 1000).astimezone()
    try:
        timestamp = parsedate_to_datetime(headers.get("date", "")).astimezone()
    except (TypeError, ValueError):
        pass
    return Email(
        id=message["id"],
        thread_id=message["threadId"],
        sent_at=timestamp.date().isoformat(),
        sender=headers.get("from", ""),
        subject=headers.get("subject", ""),
        body=_payload_text(message["payload"]),
    )


def _payload_text(payload: dict) -> str:
    chunks: list[str] = []
    if payload.get("mimeType") in {"text/plain", "text/html"}:
        data = payload.get("body", {}).get("data")
        if data:
            chunks.append(base64.urlsafe_b64decode(data + "==").decode(errors="replace"))
    for part in payload.get("parts", []):
        chunks.append(_payload_text(part))
    text = unescape("\n".join(chunks))
    return re.sub(r"<[^>]+>", " ", text)
