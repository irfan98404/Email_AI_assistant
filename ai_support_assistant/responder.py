# responder.py
import os
from openai import OpenAI
from categorizer import categorize_email
from email_fetcher import fetch_emails
from database import SessionLocal, Email

def save_response_to_db(email_data, ai_response):
    session = SessionLocal()
    try:
        db_email = session.query(Email).filter_by(
            sender=email_data.get("from"),
            subject=email_data.get("subject"),
            date=email_data.get("date")
        ).first()
        if db_email:
            db_email.response = ai_response
            session.commit()
            print(f"💾 Saved AI response for email from {email_data.get('from')}")
    except Exception as e:
        print("❌ Error saving response:", e)
        session.rollback()
    finally:
        session.close()

# Load OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def generate_response(email):
    # Categorize email first (sentiment + urgency)
    categorized = categorize_email(email)

    # Prompt for the LLM
    prompt = f"""
    You are an AI customer support assistant.
    The following email was received:

    From: {categorized['from']}
    Subject: {categorized['subject']}
    Body: {categorized['body']}
    Sentiment: {categorized['sentiment']}
    Priority: {categorized['priority']}

    Please draft a professional and empathetic reply to this email.
    If the email shows frustration (negative sentiment or urgent priority), 
    acknowledge the frustration before suggesting help.
    """

    # Call OpenAI GPT
    response = client.chat.completions.create(
        model="gpt-4o-mini",  # smaller + cheaper; change to gpt-4 for more power
        messages=[{"role": "user", "content": prompt}],
        max_tokens=300,
        temperature=0.7
    )

    return response.choices[0].message.content.strip()

if __name__ == "__main__":
    emails = fetch_emails()
    for email in emails:
        reply = generate_response(email)
        print("\n📩 Original Email:")
        print(email)
        print("\n✉️ Suggested AI Response:")
        print(reply)
        print("-" * 60)

        # 💾 Save the response into the database
        save_response_to_db(email, reply)

