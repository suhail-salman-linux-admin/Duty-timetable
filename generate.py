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
DEFAULT_WA_PHONE = ""  # Optional: e.g. "9198XXXXXXXX"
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
    warning_block = f'<div class="err">Sheet Warning: {safe_error}</div>' if error_msg else ""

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
        <h2 style="margin:0;">{safe_title}</h2>
        <div class="meta" style="margin:2px 0 0;">Master PIN ya apna batch/row PIN daalein.</div>
      </div>
    </div>
    <div class="row" style="margin-top:16px;">
      <input id="pinInput" type="password" placeholder="Enter PIN" onkeydown="if(event.key==='Enter')unlock()" />
      <button type="button" onclick="unlock()">Unlock</button>
    </div>
    <div class="err" id="errMsg"></div>
    {warning_block}
  </div>

  <div class="box hidden" id="appBox">
    <div class="row" style="justify-content:space-between;">
      <div class="brand">
        <div class="monogram" aria-hidden="true">{safe_monogram}</div>
        <h2 style="margin:0;">{safe_title}</h2>
      </div>
      <div class="row">
        <select id="branchFilter" onchange="renderTable()">
          <option value="">All Branches</option>
        </select>
        <input id="searchInput" type="text" placeholder="Search batch / faculty / time..." oninput="renderTable()" />
        <button type="button" class="wa-btn" onclick="sendVisibleToWhatsApp()">Send on WhatsApp</button>
        <button type="button" class="secondary" onclick="lockApp()">Lock</button>
      </div>
    </div>
    <div class="meta" id="countMeta"></div>
    <div class="table-wrap">
      <table>
        <thead><tr id="theadRow"></tr></thead>
        <tbody id="tbodyRows"></tbody>
      </table>
    </div>
  </div>

  <script>
    const DATA = {payload};
    const MASTER_PIN = "{DEFAULT_PIN}";
    const DEFAULT_WA_PHONE = "{DEFAULT_WA_PHONE}".replace(/\\D/g, "");
    let activePin = "";

    function unlock() {{
      const pin = document.getElementById("pinInput").value.trim();
      const hasRowPin = pin !== "" && DATA.some(r => (r.pin || "").trim() === pin);
      if (pin === MASTER_PIN || hasRowPin) {{
        activePin = pin;
        document.getElementById("errMsg").textContent = "";
        document.getElementById("lockBox").classList.add("hidden");
        document.getElementById("appBox").classList.remove("hidden");
        populateBranches();
        renderTable();
      }} else {{
        document.getElementById("errMsg").textContent = "Galat PIN. Dobara try karein.";
      }}
    }}

    function lockApp() {{
      activePin = "";
      document.getElementById("pinInput").value = "";
      document.getElementById("appBox").classList.add("hidden");
      document.getElementById("lockBox").classList.remove("hidden");
    }}

    function populateBranches() {{
      const select = document.getElementById("branchFilter");
      const branches = [...new Set(
        DATA.map(r => (r.branch || "").trim()).filter(Boolean)
      )].sort();
      select.innerHTML = '<option value="">All Branches</option>' +
        branches.map(b => `<option value="${{escapeHtml(b)}}">${{escapeHtml(b)}}</option>`).join("");
    }}

    function escapeHtml(val) {{
      return String(val)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }}

    function getVisibleRows() {{
      const branch = document.getElementById("branchFilter").value;
      const q = (document.getElementById("searchInput").value || "").trim().toLowerCase();

      return DATA.filter(r => {{
        const rowPin = (r.pin || "").trim();
        const pinOk = activePin === MASTER_PIN || rowPin === activePin;
        const rowBranch = (r.branch || "").trim();
        const branchOk = !branch || rowBranch === branch;
        const textOk = !q || Object.entries(r).some(([k, v]) =>
          k !== "pin" && String(v).toLowerCase().includes(q)
        );
        return pinOk && branchOk && textOk;
      }});
    }}

    function renderTable() {{
      const visible = getVisibleRows();
      const baseCols = (visible[0] ? Object.keys(visible[0]) : (DATA[0] ? Object.keys(DATA[0]) : ["status"]))
        .filter(c => c !== "pin");
      const cols = baseCols.length ? baseCols : ["status"];

      document.getElementById("theadRow").innerHTML =
        cols.map(c => `<th>${{escapeHtml(c.toUpperCase())}}</th>`).join("");

      document.getElementById("tbodyRows").innerHTML = visible.length
        ? visible.map(r => `<tr>${{cols.map(c => `<td>${{escapeHtml(r[c] || "")}}</td>`).join("")}}</tr>`).join("")
        : `<tr><td colspan="${{cols.length}}">No matching records</td></tr>`;

      document.getElementById("countMeta").textContent = `Showing ${{visible.length}} record(s)`;
    }}

    function formatVisibleTimetableText() {{
      const rows = getVisibleRows();
      if (!rows.length) return "Duty Timetable: No records found.";

      const cols = Object.keys(rows[0]).filter(c => !["pin", "phone", "whatsapp", "mobile"].includes(c));
      const lines = rows.map((r, i) => {{
        const details = cols.map(c => `${{c.toUpperCase()}}: ${{r[c] || ""}}`).join(" | ");
        return `${{i + 1}}. ${{details}}`;
      }});

      const raw = [`Duty Timetable (${{activePin}})`, ...lines].join("\\n");
      return raw.slice(0, 1500);
    }}

    function sendVisibleToWhatsApp() {{
      const msg = encodeURIComponent(formatVisibleTimetableText());
      const url = DEFAULT_WA_PHONE
        ? `https://wa.me/${{DEFAULT_WA_PHONE}}?text=${{msg}}`
        : `https://wa.me/?text=${{msg}}`;

      const link = document.createElement("a");
      link.href = url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      document.body.appendChild(link);
      link.click();
      link.remove();
    }}
  </script>
</body>
</html>
"""


def main() -> None:
    os.makedirs("docs", exist_ok=True)
    nojekyll_path = os.path.join("docs", ".nojekyll")
    if not os.path.exists(nojekyll_path):
        with open(nojekyll_path, "w", encoding="utf-8"):
            pass

    error_msg = ""
    try:
        rows = fetch_rows(SHEET_CSV_URL)
        if not rows:
            error_msg = "Sheet CSV empty hai ya headers match nahi hue."
    except Exception as exc:
        rows = []
        error_msg = str(exc)

    html_content = build_html(rows, error_msg=error_msg)
    with open(os.path.join("docs", "index.html"), "w", encoding="utf-8") as f:
        f.write(html_content)


if __name__ == "__main__":
    main()
