import argparse
import json
from pathlib import Path

from .dedupe import merge
from .extractor import extract
from .gmail import search
from .google_auth import authenticate
from .sheets import sync
from .state import State


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync Gmail internship applications to Google Sheets.")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--credentials", default="credentials.json")
    parser.add_argument("--token", default="token.json")
    parser.add_argument("--state", default="state.json")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--start-now",
        action="store_true",
        help="Initialize the cursor now and process only future email.",
    )
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text())
    state_path = Path(args.state)
    state = State.load(state_path)
    if args.start_now:
        state.initialize_now(state_path)
        print(f"Cursor initialized at {state.last_successful_run}; future runs are incremental.")
        return
    creds = authenticate(Path(args.credentials), Path(args.token))
    emails = search(creds, state.search_after(config["after"]))
    emails = [email for email in emails if email.id not in state.processed_message_ids]
    applications = merge([app for email in emails if (app := extract(email))])
    print(f"Found {len(emails)} new candidate emails and {len(applications)} applications.")
    for app in applications:
        flag = " [NEEDS REVIEW]" if app.needs_review else ""
        print(f"{app.date_applied} | {app.company} | {app.title} | {app.status}{flag}")
    if not args.dry_run:
        if applications:
            sync(creds, config["spreadsheet_id"], config.get("sheet_name", "Applications"), applications)
        state.save_success(state_path, [email.id for email in emails])
        print("Google Sheet synchronized.")


if __name__ == "__main__":
    main()
