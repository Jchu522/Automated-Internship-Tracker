import json
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path


@dataclass
class State:
    last_successful_run: str | None = None
    processed_message_ids: set[str] = field(default_factory=set)
    overlap_enabled: bool = True

    @classmethod
    def load(cls, path: Path) -> "State":
        if not path.exists():
            return cls()
        data = json.loads(path.read_text())
        return cls(
            last_successful_run=data.get("last_successful_run"),
            processed_message_ids=set(data.get("processed_message_ids", [])),
            overlap_enabled=data.get("overlap_enabled", True),
        )

    def search_after(self, configured_after: str) -> str:
        if not self.last_successful_run:
            return configured_after
        cursor = datetime.strptime(self.last_successful_run, "%Y-%m-%d").date()
        if not self.overlap_enabled:
            return max(configured_after, cursor.isoformat())
        overlap = cursor - timedelta(days=1)
        return max(configured_after, overlap.isoformat())

    def save_success(self, path: Path, message_ids: list[str]) -> None:
        self.last_successful_run = date.today().isoformat()
        self.overlap_enabled = True
        self.processed_message_ids.update(message_ids)
        path.write_text(json.dumps({
            "last_successful_run": self.last_successful_run,
            "processed_message_ids": sorted(self.processed_message_ids),
            "overlap_enabled": self.overlap_enabled,
        }, indent=2) + "\n")

    def initialize_now(self, path: Path) -> None:
        self.last_successful_run = date.today().isoformat()
        self.overlap_enabled = False
        path.write_text(json.dumps({
            "last_successful_run": self.last_successful_run,
            "processed_message_ids": sorted(self.processed_message_ids),
            "overlap_enabled": self.overlap_enabled,
        }, indent=2) + "\n")
