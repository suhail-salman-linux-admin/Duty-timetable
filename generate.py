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
      --accent: #38bdf8;
      --wa: #22c55e;
      --danger: #f87171;
    }}
    * {{ box-sizing: border-box; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }}
    body {{ margin: 0; background: var(--bg); color: var(--text); padding: 24px; }}
    .box {{ max-width: 1080px; margin: 0 auto; background: var(--card); border: 1px solid var(--border); padding: 24px; border-radius: 14px; }}
    .row {{ display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }}
    .brand {{ display: flex; align-items: center; gap: 12px; }}
    .monogram {{
      width: 44px;
      height: 44px;
      border-radius: 12px;
      display: grid;
      place-items: center;
      background: linear-gradient(135deg, var(--accent), #0284c7);
      color: #0f172a;
      font-weight: 800;
      font-size: 16px;
      letter-spacing: 0.06em;
      box-shadow: 0 6px 18px rgba(56, 189, 248, 0.25);
      flex-shrink: 0;
    }}
    input, select, button {{ padding: 10px 14px; border-radius: 8px; border: 1px solid var(--border); font-size: 14px; }}
    input, select {{ background: #0f172a; color: var(--text); min-width: 180px; }}
    button {{ background: var(--accent); color: #0f172a; font-weight: 700; cursor: pointer; border: none; }}
    button.wa-btn {{ background: var(--wa); color: #052e16; }}
    button.secondary {{ background: transparent; color: var(--text); border: 1px solid var(--border); }}
    .table-wrap {{ overflow-x: auto; margin-top: 18px; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th, td {{ border-bottom: 1px solid var(--border); padding: 10px 12px; text-align: left; font-size: 14px; white-space: nowrap; }}
    th {{ color: var(--accent); position: sticky; top: 0; background: var(--card); }}
    .hidden {{ display: none; }}
    .err {{ color: var(--danger); margin-top: 10px; font-size: 14px; }}
    .meta {{ color: var(--muted); font-size: 13px; margin-top: 8px; }}
  </style>
</head>
<body>
  <div class="box" id="lockBox">
    <div class="brand">
      <div class="monogram" aria-hidden="true">{safe_monogram}</div>
      <div>
        <h2 style="margin:0;">{safe_title
