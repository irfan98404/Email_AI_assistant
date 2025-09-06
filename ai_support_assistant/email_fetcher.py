# email_fetcher.py
from dotenv import load_dotenv
import os
from imap_tools import MailBox
import json

load_dotenv()

EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")
EMAIL_SERVER = os.getenv("EMAIL_SERVER", "imap.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", 993))

SUPPORT_KEYWORDS = ["support", "help", "query", "request"]

def fetch_support_emails(limit=50):
    emails = []
    with MailBox(EMAIL_SERVER).login(EMAIL_USER, EMAIL_PASS) as mailbox:
        print("✅ Connected to mailbox. Fetching latest emails...")
        for msg in mailbox.fetch(limit=limit, reverse=True):
            subject = (msg.subject or "").strip()
            body = (msg.text or msg.html or "").strip()
            # case-insensitive subject match OR keyword in body
            if any(k in (subject.lower() + " " + body.lower()) for k in SUPPORT_KEYWORDS):
                emails.append({
                    "from": msg.from_,
                    "subject": subject,
                    "body": body,
                    "date": getattr(msg, "date_str", str(msg.date))
                })
    return emails

if __name__ == "__main__":
    mails = fetch_support_emails(limit=20)
    print(f"Found {len(mails)} support-like emails.")
    print(json.dumps(mails, indent=2))
