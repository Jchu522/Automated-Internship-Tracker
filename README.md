# Automated Internship Tracker

Search Gmail for internship application confirmations and status updates, deduplicate them, and synchronize a Google Sheet.

## What it does

- Searches overlapping Gmail queries for confirmations, recruiter mail, assessments, interviews, and rejections.
- Extracts date, company, title, status, and a Gmail source link.
- Merges later status updates into the original application.
- Updates existing Sheet rows using a stable company/title key.
- Flags inferred or incomplete records as `Needs review`.
- Uses Gmail read-only access and never changes email.

## Setup

1. Create a Google Cloud project.
2. Enable **Gmail API** and **Google Sheets API**.
3. Configure the OAuth consent screen.
4. Create an OAuth client for a **Desktop app**.
5. Download the credential file as `credentials.json` in this directory.
6. Create a Google Sheet with a tab named `Applications`; copy its ID from the URL.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp config.example.json config.json
```

Edit `config.json`:

```json
{
  "spreadsheet_id": "1abc...",
  "sheet_name": "Applications",
  "after": "2026-05-01"
}
```

Preview without writing:

```bash
internship-tracker --dry-run
```

Synchronize:

```bash
internship-tracker
```

If a historical sheet is already populated, initialize the cursor so the first
scheduled run processes only future mail:

```bash
internship-tracker --start-now
```

Successful runs update `state.json` with the last run date and processed Gmail
message IDs. Each subsequent search overlaps one day and ignores processed IDs,
which avoids both missed same-day email and repeated work.

The first run opens Google OAuth in your browser and creates `token.json`. Credentials, tokens, local configuration, and databases are excluded from Git.

## Testing

```bash
pytest
```

## Automation

After one interactive OAuth run, schedule the command locally with `cron` or `launchd`. A local scheduler is simpler than GitHub Actions because it avoids uploading your long-lived Gmail OAuth token to GitHub.

Example cron entry for noon daily:

```cron
0 12 * * * /bin/zsh "/absolute/path/to/Automated-Internship-Tracker/run_daily.sh"
```

## Important limitation

Email templates vary widely. The parser deliberately marks uncertain company names, titles, and inferred application dates for review. Add sender-specific patterns in `extractor.py` as you encounter new portals.
