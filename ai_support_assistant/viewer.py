# viewer.py
from database import SessionLocal, Email

def view_emails():
    session = SessionLocal()
    try:
        emails = session.query(Email).all()
        if not emails:
            print("⚠️ No emails found in the database.")
            return

        for e in emails:
            print("\n📩 Email:")
            print(f"From: {e.sender}")
            print(f"Subject: {e.subject}")
            print(f"Body: {e.body}")
            print(f"Date: {e.date}")
            print(f"Sentiment: {e.sentiment}, Priority: {e.priority}")
            print(f"AI Response: {e.response if e.response else '❌ No response yet'}")
            print("-" * 60)

    finally:
        session.close()

if __name__ == "__main__":
    view_emails()
