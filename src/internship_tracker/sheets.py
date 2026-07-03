from googleapiclient.discovery import build

HEADERS = ["Date Applied", "Company", "Title", "Status", "Source / Notes", "_key"]


def sync(creds, spreadsheet_id: str, sheet_name: str, applications) -> None:
    service = build("sheets", "v4", credentials=creds)
    values_api = service.spreadsheets().values()
    existing = values_api.get(
        spreadsheetId=spreadsheet_id, range=f"'{sheet_name}'!A:F"
    ).execute().get("values", [])
    by_key = {
        row[5]: index + 1
        for index, row in enumerate(existing)
        if len(row) > 5 and row[5] and row[5] != "_key"
    }
    updates = []
    appends = []
    for app in applications:
        row = app.row()
        if app.key in by_key:
            updates.append({
                "range": f"'{sheet_name}'!A{by_key[app.key]}:F{by_key[app.key]}",
                "values": [row],
            })
        else:
            appends.append(row)
    if not existing:
        appends.insert(0, HEADERS)
    if updates:
        values_api.batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={"valueInputOption": "USER_ENTERED", "data": updates},
        ).execute()
    if appends:
        values_api.append(
            spreadsheetId=spreadsheet_id,
            range=f"'{sheet_name}'!A:F",
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": appends},
        ).execute()
