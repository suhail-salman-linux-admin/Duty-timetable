import csv
import html
import io
import json
import os
import urllib.request

SHEET_CSV_URL = (
    "https://docs.google.com/spreadsheets/d/e/"
    "2PACX-1vRJF95SAxatZceQBt9dAOmngR1AE0tJZX_BTtEZ7rkZ__XhCwtZXiNAWQsPNZDUydxyhyok8wgpET3P/"
    "pub?output=csv"
)
DEFAULT_PIN = "1234"
DEFAULT_WA_PHONE = ""  # Optional: e.g. "9198XXXXXXXX" for a fixed recipient
MONOGRAM_TEXT = "DT"
APP_TITLE = "Duty Timetable"


def fetch_rows(url: str) -> list[dict[str, str]]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; TimetableBuilder/1.0)",
            "Accept": "text/csv,text/plain,*/*",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8-sig", errors="replace")

    reader = csv.DictReader(io.StringIO(raw))
    rows: list[dict[str, str]] = []
    for record in reader:
        cleaned = {
            (k or "").replace("\ufeff", "").strip().lower(): (v or "").strip()
            for k, v in record.items()
            if k is not None
        }
        if any(cleaned.values()):
            rows.append(cleaned)
    return rows


def build_html(rows: list[dict[str, str]], error_msg: str = "") -> str:
    payload = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
    safe_error = html.escape(error_msg)
    safe_monogram = html.escape(MONOGRAM_TEXT)
    safe_title = html.escape(APP_TITLE)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_title} Dashboard</title>
  <style>
    :root {{
      --bg: #0f172a;
      --card: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #38bdf8
