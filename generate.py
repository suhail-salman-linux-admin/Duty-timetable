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
        <button type="button" class="wa-btn" id="waShareBtn" onclick="sendVisibleToWhatsApp()">Send Image on WhatsApp</button>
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
    const MONOGRAM = "{safe_monogram}";
    const TITLE = "{safe_title}";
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

    function fitText(ctx, text, maxWidth) {{
      let s = String(text ?? "");
      if (ctx.measureText(s).width <= maxWidth) return s;
      while (s.length > 1 && ctx.measureText(s + "…").width > maxWidth) {{
        s = s.slice(0, -1);
      }}
      return s + "…";
    }}

    async function renderTimetableBlob() {{
      const rows = getVisibleRows();
      const cols = (rows[0] ? Object.keys(rows[0]) : (DATA[0] ? Object.keys(DATA[0]) : ["status"]))
        .filter(c => !["pin", "phone", "whatsapp", "mobile"].includes(c));
      const activeCols = cols.length ? cols : ["status"];

      const branch = document.getElementById("branchFilter").value || "All Branches";
      const q = (document.getElementById("searchInput").value || "").trim();
      const nowText = new Date().toLocaleString("en-IN", {{ dateStyle: "medium", timeStyle: "short" }});

      const pad = 36;
      const headerH = 120;
      const colHeaderH = 46;
      const rowH = 42;
      const footerH = 44;
      const visibleCount = Math.max(rows.length, 1);

      const colW = 210;
      const tableW = Math.max(760, activeCols.length * colW);
      const width = tableW + pad * 2;
      const height = pad + headerH + colHeaderH + visibleCount * rowH + footerH + pad;

      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");

      // Background
      ctx.fillStyle = "#0f172a";
      ctx.fillRect(0, 0, width, height);

      // Card container
      ctx.fillStyle = "#1e293b";
      ctx.strokeStyle = "#334155";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.roundRect(pad - 8, pad - 8, width - (pad - 8) * 2, height - (pad - 8) * 2, 18);
      ctx.fill();
      ctx.stroke();

      // Monogram badge
      const grad = ctx.createLinearGradient(pad, pad, pad + 56, pad + 56);
      grad.addColorStop(0, "#38bdf8");
      grad.addColorStop(1, "#0284c7");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.roundRect(pad, pad, 56, 56, 14);
      ctx.fill();

      ctx.fillStyle = "#0f172a";
      ctx.font = "800 22px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(MONOGRAM, pad + 28, pad + 29);

      // Title & subtitle
      ctx.textAlign = "left";
      ctx.fillStyle = "#f8fafc";
      ctx.font = "700 28px system-ui, sans-serif";
      ctx.fillText(TITLE, pad + 72, pad + 22);

      ctx.fillStyle = "#94a3b8";
      ctx.font = "500 15px system-ui, sans-serif";
      const sub = `PIN: ${{activePin || "-"}}  •  Branch: ${{branch}}${{q ? "  •  Search: " + q : ""}}  •  ${{rows.length}} row(s)`;
      ctx.fillText(fitText(ctx, sub, width - pad * 2 - 80), pad + 72, pad + 52);

      const tableTop = pad + headerH;

      // Table header row
      ctx.fillStyle = "#0f172a";
      ctx.fillRect(pad, tableTop, tableW, colHeaderH);
      ctx.fillStyle = "#38bdf8";
      ctx.font = "700 14px system-ui, sans-serif";
      ctx.textBaseline = "middle";
      activeCols.forEach((c, idx) => {{
        const x = pad + idx * colW + 14;
        ctx.fillText(fitText(ctx, c.toUpperCase(), colW - 24), x, tableTop + colHeaderH / 2);
      }});

      // Data rows
      if (!rows.length) {{
        ctx.fillStyle = "#94a3b8";
        ctx.font = "500 16px system-ui, sans-serif";
        ctx.fillText("No matching records", pad + 14, tableTop + colHeaderH + rowH / 2);
      }} else {{
        rows.forEach((r, rIdx) => {{
          const y = tableTop + colHeaderH + rIdx * rowH;
          if (rIdx % 2 === 1) {{
            ctx.fillStyle = "rgba(15, 23, 42, 0.45)";
            ctx.fillRect(pad, y, tableW, rowH);
          }}
          ctx.strokeStyle = "#334155";
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(pad, y + rowH);
          ctx.lineTo(pad + tableW, y + rowH);
          ctx.stroke();

          ctx.fillStyle = "#f8fafc";
          ctx.font = "500 15px system-ui, sans-serif";
          activeCols.forEach((c, cIdx) => {{
            const x = pad + cIdx * colW + 14;
            ctx.fillText(fitText(ctx, r[c] || "", colW - 24), x, y + rowH / 2);
          }});
        }});
      }}

      // Footer
      ctx.fillStyle = "#94a3b8";
      ctx.font = "400 13px system-ui, sans-serif";
      ctx.fillText(`Generated: ${{nowText}}`, pad, height - pad - 10);

      return await new Promise(resolve => canvas.toBlob(resolve, "image/png"));
    }}

    async function sendVisibleToWhatsApp() {{
      const btn = document.getElementById("waShareBtn");
      const oldLabel = btn.textContent;
      btn.textContent = "Preparing Image...";
      btn.disabled = true;

      try {{
        const blob = await renderTimetableBlob();
        if (!blob) throw new Error("Image render failed");

        const file = new File([blob], "duty-timetable.png", {{ type: "image/png" }});
        const caption = `${{TITLE}} (PIN: ${{activePin || "-"}})`;

        if (navigator.canShare && navigator.canShare({{ files: [file] }})) {{
          await navigator.share({{
            title: TITLE,
            text: caption,
            files: [file]
          }});
          return;
        }}

        // Fallback for desktop browsers: download PNG + open WhatsApp chat
        const dlUrl = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = dlUrl;
        a.download = "duty-timetable.png";
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(dlUrl), 4000);

        const waUrl = DEFAULT_WA_PHONE
          ? `https://wa.me/${{DEFAULT_WA_PHONE}}?text=${{encodeURIComponent(caption)}}`
          : `https://wa.me/?text=${{encodeURIComponent(caption)}}`;
        window.open(waUrl, "_blank", "noopener,noreferrer");
      }} catch (err) {{
        alert("Image share nahi ho paaya: " + (err && err.message ? err.message : err));
      }} finally {{
        btn.textContent = oldLabel;
        btn.disabled = false;
      }}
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
