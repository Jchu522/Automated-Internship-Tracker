import re

from .models import Application, Email

STATUS_RULES = [
    ("Rejected", r"not moving forward|decided not to move forward|regret to inform|filled the position"),
    ("Assessment invited", r"assessment invitation|invite you to complete.+assessment"),
    ("Interview invited", r"invited to interview|schedule.+interview|intro call"),
    ("Under review", r"under review|reviewing your application"),
    ("Received", r"application (?:has been |was )?received|received your application|thank you for applying"),
]

PORTALS = {
    "myworkday.com": None,
    "greenhouse-mail.io": None,
    "hire.lever.co": None,
    "ashbyhq.com": None,
    "amazon.jobs": "Amazon",
}


def extract(email: Email) -> Application | None:
    text = _clean(f"{email.subject}\n{email.body}")
    lowered = text.lower()
    if not _looks_like_application(lowered):
        return None

    company = _company(text, email.sender)
    title = _title(text)
    status = next(
        (name for name, pattern in STATUS_RULES if re.search(pattern, lowered, re.I | re.S)),
        "Needs review",
    )
    date = _explicit_date(text) or email.sent_at
    needs_review = not company or not title or status == "Needs review"
    company = company or "Unknown company"
    title = title or "Internship role (title unclear)"
    return Application(
        date_applied=date,
        company=company,
        title=title,
        status=status,
        source_subject=email.subject,
        source_url=f"https://mail.google.com/mail/u/0/#all/{email.id}",
        message_ids=[email.id],
        needs_review=needs_review or _explicit_date(text) is None,
    )


def _looks_like_application(text: str) -> bool:
    evidence = (
        "thank you for applying",
        "application received",
        "received your application",
        "application has been received",
        "application status",
        "assessment invitation",
        "invited to interview",
        "not moving forward",
        "regret to inform",
    )
    return any(term in text for term in evidence) and any(
        term in text for term in ("intern", "summer analyst", "application")
    )


def _company(text: str, sender: str) -> str | None:
    patterns = [
        r"(?:role|position|opening)\s+at\s+([A-Z][A-Za-z0-9.&' -]{1,50}?)(?:[.!]|\s+and\b|$)",
        r"applying\s+(?:to|at)\s+([A-Z][A-Za-z0-9.&' -]{1,50}?)(?:\s+for\b|[.!]|$)",
        r"application\s+to\s+([A-Z][A-Za-z0-9.&' -]{1,50}?)(?::|[.!]|\s+for\b|$)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return _trim(match.group(1))
    sender_lower = sender.lower()
    for domain, company in PORTALS.items():
        if domain in sender_lower and company:
            return company
    display = re.match(r'"?([^"<]+)', sender)
    if display and "no-reply" not in display.group(1).lower():
        return _trim(display.group(1))
    return None


def _title(text: str) -> str | None:
    patterns = [
        r"(?:regarding\s+)?([^\n.]{4,120}?(?:intern|internship|summer analyst)[^\n.]*?)\s+application\b",
        r"(?:position|role|opening):?\s+([^\n.]{4,120}?(?:intern|internship|summer analyst)[^\n.]*)",
        r"(?:for|to)\s+the\s+([^\n.]{4,120}?(?:intern|internship|summer analyst)[^\n.]*)\s+(?:role|position|at)",
        r"application\s+for\s+(?:the\s+)?([^\n.]{4,120}?(?:intern|internship|summer analyst)[^\n.]*)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return _trim(match.group(1))
    return None


def _explicit_date(text: str) -> str | None:
    match = re.search(r"application date:?\s*(20\d{2})[ /-](\w+|\d{1,2})[ /-](\d{1,2})", text, re.I)
    if not match:
        return None
    year, month, day = match.groups()
    months = {name.lower(): index for index, name in enumerate(
        ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    )}
    month_number = int(month) if month.isdigit() else months.get(month[:3].lower())
    return f"{year}-{month_number:02d}-{int(day):02d}" if month_number else None


def _clean(value: str) -> str:
    return re.sub(r"[ \t]+", " ", value).strip()


def _trim(value: str) -> str:
    return re.split(r"\s{2,}|\b(?:and will|we will|where|which)\b", value.strip())[0].strip(" -:,")
