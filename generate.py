import json
import os
from datetime import datetime
import pandas as pd

os.makedirs("docs", exist_ok=True)
today_str = datetime.now().strftime("%A, %d %B %Y")

SHEET_CSV_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRJF95SAxatZceQBt9dAOmngR1AE0tJZX_BTtEZ7rkZ__XhCwtZXiNAWQsPNZDUydxyhyok8wgpET3P/pub?output=csv"
df = pd.read_csv(SHEET_CSV_URL)

branch_map = {
    "red": ("Umar Plaza", "#8b261d"),
    "green": ("Kabir Colony", "#4d7c2c"),
    "black": ("IT Palm Court", "#111111"),
}

data = {}
for _, row in df.iterrows():
    pin = str(row["pin"]).strip().upper()
    branch_key = str(row["branch"]).strip().lower()
    branch_name, color = branch_map.get(branch_key, ("Branch", "#1e293b"))
    classes = str(row["content"]).replace("\\n", "<br>").replace("\n", "<br>")

    data[pin] = {
        "batch": str(row["batch"]).strip(),
        "branch": branch_name,
        "color": color,
        "content": classes,
    }

json_data = json.dumps(data, ensure_ascii=False)

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Duty Society Timetable</title>
<style>
  body {{ font-family: Arial, sans-serif; background: #f1f5f9; margin: 0; padding: 16px; display: flex; justify-content: center; align-items: center; min-height: 92vh; }}
  .card {{ background: #fff; width: 100%; max-width: 420px; border-radius: 12px; box-shadow: 0 6px 18px rgba(0,0,0,0.08); overflow: hidden; text-align: center; }}
  .top {{ background: #0f172a; color: #fff; padding: 18px; }}
  .top h2 {{ margin: 0; font-size: 22px; }}
  .top p {{ margin: 6px 0 0; font-size: 13px; opacity: 0.9; }}
  .body {{ padding: 22px 18px; }}
  input {{ width: 80%; padding: 11px; font-size: 16px; border: 1.5px solid #cbd5e1; border-radius: 8px; text-align: center; margin-top: 8px; text-transform: uppercase; }}
  button {{ margin-top: 12px; padding: 11px 28px; font-size: 15px; background: #0f172a; color: #fff; border: none; border-radius: 8px; cursor: pointer; font-weight: bold; }}
  .back-btn {{ background: #64748b; margin-top: 16px; padding: 8px 18px; font-size: 13px; }}
  .err {{ color: #dc2626; font-size: 13px; margin-top: 8px; display: none; }}
  .schedule {{ font-size: 17px; font-weight: bold; line-height: 1.9; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 16px; margin-top: 12px; }}
  .date {{ font-size: 14px; font-weight: bold; color: #475569; }}
</style>
</head>
<body>
  <div class="card" id="login">
    <div class="top">
      <h2>Duty Society Coaching</h2>
      <p>Daily Class Timetable</p>
    </div>
    <div class="body">
      <p style="margin:0;color:#334155;font-weight:bold;">Apna Batch PIN Dalein</p>
      <input type="text" id="pinInput" placeholder="Example: 10R606">
      <br>
      <button onclick="openSchedule()">View Timetable</button>
      <div class="err" id="err">Galat PIN hai! Dobara check karein.</div>
    </div>
  </div>

  <div class="card" id="dash" style="display:none;">
    <div class="top" id="dashTop">
      <h2 id="batchTitle"></h2>
      <p id="branchTitle"></p>
    </div>
    <div class="body">
      <div class="date">{today_str}</div>
      <div class="schedule" id="scheduleContent"></div>
      <button class="back-btn" onclick="goBack()">Dusra Batch Check Karein</button>
    </div>
  </div>

  <script>
    const SCHEDULES = {json_data};

    function openSchedule() {{
      const pin = document.getElementById('pinInput').value.trim().toUpperCase();
      if (SCHEDULES[pin]) {{
        const info = SCHEDULES[pin];
        document.getElementById('dashTop').style.background = info.color;
        document.getElementById('batchTitle').innerText = info.batch;
        document.getElementById('branchTitle').innerText = info.branch;
        document.getElementById('scheduleContent').innerHTML = info.content;
        document.getElementById('login').style.display = 'none';
        document.getElementById('dash').style.display = 'block';
        document.getElementById('err').style.display = 'none';
      }} else {{
        document.getElementById('err').style.display = 'block';
      }}
    }}

    function goBack() {{
      document.getElementById('dash').style.display = 'none';
      document.getElementById('login').style.display = 'block';
      document.getElementById('pinInput').value = '';
    }}
  </script>
</body>
</html>"""

with open("docs/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Single-URL dashboard generated: docs/index.html")
