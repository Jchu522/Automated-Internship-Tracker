from dataclasses import dataclass, field


@dataclass
class Email:
    id: str
    thread_id: str
    sent_at: str
    sender: str
    subject: str
    body: str


@dataclass
class Application:
    date_applied: str
    company: str
    title: str
    status: str
    source_subject: str
    source_url: str
    message_ids: list[str] = field(default_factory=list)
    needs_review: bool = False

    @property
    def key(self) -> str:
        return f"{normalize(self.company)}|{normalize(self.title)}"

    def row(self) -> list[str]:
        notes = self.source_subject
        if self.needs_review:
            notes = f"Needs review: {notes}"
        return [
            self.date_applied,
            self.company,
            self.title,
            self.status,
            f"{notes}\n{self.source_url}",
            self.key,
        ]


def normalize(value: str) -> str:
    return " ".join(
        "".join(c.lower() if c.isalnum() else " " for c in value).split()
    )
