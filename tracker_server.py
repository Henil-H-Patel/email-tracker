"""
Email Open Tracker — Henil

Tiny Flask server that serves a 1x1 tracking pixel.
When recipient opens email → their client loads the pixel → open is logged.

Deploy FREE on Render.com:
  1. Push this file to GitHub
  2. Go to render.com -> New Web Service -> connect repo
  3. Set: Build Command = pip install flask
          Start Command = python tracker_server.py
  4. Copy your Render URL -> paste into TRACKER_BASE_URL in outreach.py

Local testing (ngrok):
  python3 tracker_server.py
  ngrok http 5001
  Copy the https URL -> paste into TRACKER_BASE_URL
"""

import csv
import uuid
import os
from datetime import datetime
from pathlib import Path
from flask import Flask, send_file, request, abort
import io

app = Flask(__name__)

# Log file path — same logs/ folder as outreach
LOG_FILE = Path("logs/email_opens.csv")
LOG_HEADERS = ["opened_at", "email_id", "to_email", "company", "subject", "ip", "user_agent"]


def init_log():
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not LOG_FILE.exists():
        with open(LOG_FILE, "w", newline="") as f:
            csv.DictWriter(f, fieldnames=LOG_HEADERS).writeheader()


def log_open(email_id, to_email, company, subject, ip, user_agent):
    init_log()
    with open(LOG_FILE, "a", newline="") as f:
        csv.DictWriter(f, fieldnames=LOG_HEADERS).writerow({
            "opened_at":  datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "email_id":   email_id,
            "to_email":   to_email,
            "company":    company,
            "subject":    subject,
            "ip":         ip,
            "user_agent": user_agent[:100] if user_agent else "",
        })
    print(f"[OPEN] {to_email} | {company} | {datetime.now().strftime('%H:%M:%S')}")


@app.route("/pixel/<email_id>.png")
def tracking_pixel(email_id):
    """
    Serve 1x1 transparent PNG and log the open.
    URL format: /pixel/{email_id}.png?e=email&c=company&s=subject
    """
    to_email   = request.args.get("e", "")
    company    = request.args.get("c", "")
    subject    = request.args.get("s", "")
    ip         = request.headers.get("X-Forwarded-For", request.remote_addr)
    user_agent = request.headers.get("User-Agent", "")

    log_open(email_id, to_email, company, subject, ip, user_agent)

    # Return a 1x1 transparent PNG
    pixel = (
        b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01'
        b'\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89'
        b'\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01'
        b'\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82'
    )
    return send_file(
        io.BytesIO(pixel),
        mimetype="image/png",
        max_age=0
    )


@app.route("/opens")
def view_opens():
    """Simple HTML view of all email opens."""
    init_log()
    rows = []
    try:
        with open(LOG_FILE, "r") as f:
            reader = csv.DictReader(f)
            rows   = list(reader)
    except Exception:
        pass

    html = "<h2>Email Opens</h2><table border='1' cellpadding='5'>"
    html += "<tr><th>Opened At</th><th>To</th><th>Company</th><th>Subject</th></tr>"
    for row in reversed(rows):
        html += f"<tr><td>{row['opened_at']}</td><td>{row['to_email']}</td>"
        html += f"<td>{row['company']}</td><td>{row['subject']}</td></tr>"
    html += "</table>"
    html += f"<p>Total opens: {len(rows)}</p>"
    return html


@app.route("/health")
def health():
    return "OK"


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    print(f"Tracker running on port {port}")
    print(f"View opens at: http://localhost:{port}/opens")
    app.run(host="0.0.0.0", port=port)