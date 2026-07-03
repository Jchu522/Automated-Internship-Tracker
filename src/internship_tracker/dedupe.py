from .models import Application, normalize

STATUS_PRIORITY = {
    "Needs review": 0,
    "Received": 1,
    "Under review": 2,
    "Assessment invited": 3,
    "Interview invited": 4,
    "Rejected": 5,
}


def merge(applications: list[Application]) -> list[Application]:
    merged: dict[str, Application] = {}
    for app in applications:
        key = app.key
        existing_key = next(
            (
                candidate
                for candidate, current in merged.items()
                if normalize(current.company) == normalize(app.company)
                and _similar(current.title, app.title)
            ),
            key,
        )
        if existing_key not in merged:
            merged[existing_key] = app
            continue
        current = merged[existing_key]
        current.date_applied = min(current.date_applied, app.date_applied)
        if STATUS_PRIORITY.get(app.status, 0) >= STATUS_PRIORITY.get(current.status, 0):
            current.status = app.status
            current.source_subject = app.source_subject
            current.source_url = app.source_url
        current.message_ids = sorted(set(current.message_ids + app.message_ids))
        current.needs_review = current.needs_review and app.needs_review
    return sorted(merged.values(), key=lambda item: item.date_applied, reverse=True)


def _similar(left: str, right: str) -> bool:
    a, b = set(normalize(left).split()), set(normalize(right).split())
    if not a or not b:
        return False
    return len(a & b) / len(a | b) >= 0.6
