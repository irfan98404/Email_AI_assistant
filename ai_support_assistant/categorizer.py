import pandas as pd
from textblob import TextBlob
from email_fetcher import fetch_emails
from database import SessionLocal, Email

def save_email_to_db(email_data):
    session = SessionLocal()
    try:
        email_entry = Email(
            sender=email_data.get("from"),
            subject=email_data.get("subject"),
            body=email_data.get("body"),
            date=email_data.get("date"),
            sentiment=email_data.get("sentiment"),
            priority=email_data.get("priority"),
            response=None  # will be filled later by responder
        )
        session.add(email_entry)
        session.commit()
        print(f"💾 Saved email from {email_data.get('from')} into database")
    except Exception as e:
        print("❌ Error saving to database:", e)
        session.rollback()
    finally:
        session.close()

# --- Urgency detection ---
def detect_urgency(text):
    urgent_keywords = [
        "immediately", "urgent", "asap", "critical",
        "not working", "error", "fail", "cannot access"
    ]
    for word in urgent_keywords:
        if word in text.lower():
            return "Urgent"
    return "Not Urgent"

# --- Sentiment analysis ---
def analyze_sentiment(text):
    blob = TextBlob(text)
    polarity = blob.sentiment.polarity
    if polarity > 0.1:
        return "Positive"
    elif polarity < -0.1:
        return "Negative"
    else:
        return "Neutral"

# --- Categorize email dict ---
def categorize_email(email):
    subject = email.get("subject", "")
    body = email.get("body", "")
    full_text = f"{subject} {body}"

    sentiment = analyze_sentiment(full_text)
    urgency = detect_urgency(full_text)

    return {
        "from": email.get("from"),
        "subject": subject,
        "body": body,
        "date": email.get("date"),
        "sentiment": sentiment,
        "priority": urgency
    }

# --- Process CSV dataset ---
def process_csv_dataset(file_path):
    # Try reading normally
    try:
        df = pd.read_csv(file_path)
    except Exception:
        # If comma doesn’t work, try semicolon
        df = pd.read_csv(file_path, sep=";")

    print("\n📂 CSV Preview (first 5 rows):")
    print(df.head())  # show first rows
    print("\n📂 CSV Columns detected:", list(df.columns))

    categorized = []
    for _, row in df.iterrows():
        email = {
            "from": row.get("From") or row.get("Sender") or "unknown@example.com",
            "subject": row.get("Subject") or row.get("Title") or "",
            "body": row.get("Body") or row.get("Message") or row.get("Content") or "",
            "date": row.get("Date") or row.get("Received") or "N/A"
        }
        categorized.append(categorize_email(email))
    return categorized



if __name__ == "__main__":
    print("🔹 Processing live Gmail emails...")
    live_emails = fetch_emails()
    live_results = [categorize_email(e) for e in live_emails]

    print("\n📬 Categorized Gmail Emails:")
    for r in live_results:
        print(r)
        save_email_to_db(r)   # 💾 save into database here

    print("\n🔹 Processing dataset emails...")
    dataset_results = process_csv_dataset("Sample_Support_Emails_Dataset.csv")

    print("\n📊 Categorized Dataset Emails:")
    for r in dataset_results[:5]:  # show only first 5 for now
        print(r)
        save_email_to_db(r)   # 💾 also save dataset into database

