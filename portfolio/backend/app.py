"""
Optional Flask backend for the portfolio contact form.
------------------------------------------------------
The live site currently uses a `mailto:` link (no server needed) — this
script is a ready-to-use alternative if you ever get hosting and want the
form to submit silently (no email client popup) and land in your inbox
or a local log/database instead.

SETUP
-----
1. Install dependencies:
     pip install flask flask-cors python-dotenv

2. (Optional, to actually send emails) create a `.env` file next to this
   script with:
     SMTP_HOST=smtp.gmail.com
     SMTP_PORT=587
     SMTP_USER=your_email@gmail.com
     SMTP_PASS=your_app_password        # use an App Password, not your real password
     CONTACT_TO=slogesh1120@gmail.com

   If you skip the .env / SMTP setup, submissions are still saved to
   `submissions.log` in this folder, so nothing is lost.

3. Run it:
     python app.py
   This starts a server at http://localhost:5000

4. Point the website's form at it: in index.html, change the form's
   JS (search for "EDITABLE: CONTACT FORM BACKEND") to POST to
   http://localhost:5000/contact (or your deployed URL) instead of
   using mailto:.
"""

import os
import json
import smtplib
from datetime import datetime
from email.mime.text import MIMEText

from flask import Flask, request, jsonify
from flask_cors import CORS

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # .env support is optional

app = Flask(__name__)
CORS(app)  # allow the static site (served from a different origin) to call this API

LOG_FILE = os.path.join(os.path.dirname(__file__), "submissions.log")

SMTP_HOST = os.environ.get("SMTP_HOST")
SMTP_PORT = int(os.environ.get("SMTP_PORT", 587))
SMTP_USER = os.environ.get("SMTP_USER")
SMTP_PASS = os.environ.get("SMTP_PASS")
CONTACT_TO = os.environ.get("CONTACT_TO", "slogesh1120@gmail.com")


def save_to_log(entry: dict) -> None:
    """Always save a copy locally, regardless of whether email sending works."""
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def send_email(name: str, email: str, message: str) -> bool:
    """Send the message via SMTP. Returns True on success, False if not configured/failed."""
    if not all([SMTP_HOST, SMTP_USER, SMTP_PASS]):
        return False
    try:
        body = f"New portfolio contact form submission\n\nFrom: {name} <{email}>\n\nMessage:\n{message}"
        msg = MIMEText(body)
        msg["Subject"] = f"Portfolio contact from {name}"
        msg["From"] = SMTP_USER
        msg["To"] = CONTACT_TO
        msg["Reply-To"] = email

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_USER, [CONTACT_TO], msg.as_string())
        return True
    except Exception as e:
        print(f"[email error] {e}")
        return False


@app.route("/contact", methods=["POST"])
def contact():
    data = request.get_json(silent=True) or request.form

    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    message = (data.get("message") or "").strip()

    if not name or not email or not message:
        return jsonify({"ok": False, "error": "All fields (name, email, message) are required."}), 400

    entry = {
        "name": name,
        "email": email,
        "message": message,
        "received_at": datetime.utcnow().isoformat() + "Z",
    }
    save_to_log(entry)

    emailed = send_email(name, email, message)

    return jsonify({
        "ok": True,
        "emailed": emailed,
        "note": "Saved to submissions.log" + (" and emailed." if emailed else ". Email not configured — check .env."),
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
