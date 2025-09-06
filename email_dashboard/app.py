from flask import Flask, render_template, request, jsonify
import sqlite3
import os
import openai
import imaplib
import email
from email.utils import parsedate_to_datetime
from email.mime.text import MIMEText
import smtplib
import re
from transformers import pipeline

# ---------------- Initialize ----------------
app = Flask(__name__)
sentiment_pipeline = pipeline("sentiment-analysis")

# ---------------- Paths & API Key ----------------
DB_PATH = "C:/Users/arshi/Desktop/ai_support_assistant/emails.db"
openai.api_key = "WRITE YOUR OWN API KEY"

IMAP_HOST = 'imap.gmail.com'
EMAIL_USER = 'WRITE YOUR OWN GMAIL'
EMAIL_PASS = 'WRITE YOUR APP PASSWORD'  # App Password if 2FA enabled

# Ensure DB exists
if not os.path.exists(DB_PATH):
    raise FileNotFoundError(f"Database not found at {DB_PATH}")

# ---------------- AI Response ----------------
def generate_ai_response(subject, body, sender):
    prompt = f"""
You are a professional customer support assistant.
Write a polite, professional, and helpful response to the following email.

Sender: {sender}
Subject: {subject}
Email Body: {body}

Make the response empathetic if the user seems frustrated and provide relevant details.
"""
    try:
        response = openai.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=250
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"AI error: {e}")
        return "Your AI response could not be generated because the subscription is pending. Please upgrade your OpenAI plan to continue generating responses, or you may edit the draft manually.😊😊"

def get_sentiment(text):
    try:
        result = sentiment_pipeline(text)[0]
        label = result['label']
        if label == 'POSITIVE':
            return 'Positive'
        elif label == 'NEGATIVE':
            return 'Negative'
        else:
            return 'Neutral'
    except Exception as e:
        print(f"Sentiment analysis error: {e}")
        return 'Neutral'

# ---------------- Priority Detection ----------------
def determine_priority(subject, body):
    urgent_keywords = ['urgent', 'immediately', 'critical', 'asap', 'emergency', 'help', 'cannot']
    text = re.sub(r'[^a-z0-9\s]', '', f"{subject} {body}".lower())
    for word in urgent_keywords:
        if word in text.split():
            return "Urgent"
    return "Not Urgent"

# ---------------- Fetch New Emails ----------------
def fetch_new_emails():
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        mail = imaplib.IMAP4_SSL(IMAP_HOST)
        mail.login(EMAIL_USER, EMAIL_PASS)
        mail.select('inbox')

        status, messages = mail.search(None, 'UNSEEN')
        new_count = 0
        for num in messages[0].split():
            status, data = mail.fetch(num, '(RFC822)')
            msg = email.message_from_bytes(data[0][1])

            sender = msg['from']
            subject = msg['subject'] or "No Subject"
            date = parsedate_to_datetime(msg['date']).strftime('%Y-%m-%d %H:%M:%S')

            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == 'text/plain':
                        body = part.get_payload(decode=True).decode()
                        break
            else:
                body = msg.get_payload(decode=True).decode()

            if sender != 'unknown@example.com':
                priority = determine_priority(subject, body)
                sentiment = get_sentiment(body)
                cursor.execute("""
                    INSERT INTO emails (sender, subject, date, sentiment, priority, response, body)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (sender, subject, date, sentiment, priority, "", body))
                new_count += 1

        conn.commit()
        mail.logout()
        conn.close()
        return True, new_count
    except Exception as e:
        return False, str(e)

# ---------------- Get Emails for Dashboard ----------------
def get_emails():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, sender, subject, date, sentiment, priority, response, body
        FROM emails
        WHERE sender != 'unknown@example.com'
        AND subject IS NOT NULL
        AND subject != ''
        ORDER BY 
          CASE priority WHEN 'Urgent' THEN 1 ELSE 2 END,
          date DESC
    """)
    emails = cursor.fetchall()
    updated_emails = []

    for email_row in emails:
        email_id, sender, subject, date, sentiment, priority, response, body = email_row
        if not response or response.strip() == "":
            ai_reply = generate_ai_response(subject, body, sender)
            cursor.execute("UPDATE emails SET response = ? WHERE id = ?", (ai_reply, email_id))
            conn.commit()
        else:
            ai_reply = response

        updated_emails.append((email_id, sender, subject, date, sentiment, priority, ai_reply, body))

    conn.close()
    return updated_emails

# ---------------- Flask Routes ----------------
@app.route('/')
def dashboard():
    fetch_new_emails()
    emails = get_emails()
    return render_template('dashboard.html', emails=emails)

@app.route('/update_response', methods=['POST'])
def update_response():
    data = request.get_json()
    email_id = data.get('id')
    new_response = data.get('response')
    if not email_id or new_response is None:
        return jsonify({"status": "error", "message": "Invalid data"}), 400
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("UPDATE emails SET response = ? WHERE id = ?", (new_response, email_id))
        conn.commit()
        conn.close()
        return jsonify({"status": "success"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/send_email', methods=['POST'])
def send_email():
    data = request.get_json()
    email_id = data.get('id')
    recipient = data.get('recipient')
    subject = data.get('subject')
    body = data.get('body')

    try:
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = EMAIL_USER
        msg['To'] = recipient

        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(EMAIL_USER, EMAIL_PASS)
            server.sendmail(EMAIL_USER, recipient, msg.as_string())

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM emails WHERE id = ?", (email_id,))
        conn.commit()
        conn.close()

        return jsonify({"status": "success", "message": "Email sent successfully."})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/fetch_new', methods=['POST'])
def fetch_new_route():
    success, msg = fetch_new_emails()
    return jsonify({"status": "success" if success else "error", "message": msg})

# ---------------- Run Flask ----------------
if __name__ == '__main__':
    app.run(debug=True)
