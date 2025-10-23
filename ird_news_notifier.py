import requests
from bs4 import BeautifulSoup
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from datetime import datetime

# Configuration (using env vars)
URL = "https://www.ird.gov.lk/si/sitepages/News%20and%20Notices.aspx"
SENDER_EMAIL = os.getenv("SENDER_EMAIL")
RECEIVER_EMAIL = os.getenv("RECEIVER_EMAIL")
APP_PASSWORD = os.getenv("APP_PASSWORD")
STORED_FILE = "last_news.txt"

def fetch_latest_news():
    resp = requests.get(URL, verify=False)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Based on inspecting similar SharePoint‐style pages from IRD Sri Lanka:
    # Look for the list of announcements as <div> or <ul> etc.
    # Example: a container with class “newslist” or <table> with certain id
    # (You'll need to inspect with browser DevTools.)

    records = []

    # Suppose announcements are in a <div> with id “NewsAndNoticesList” and each <a> inside
    for a in soup.select("div[id*='NewsAndNotices'] a"):  
        title = a.get_text(strip=True)
        href = a.get("href")
        if not href:
            continue

        # Normalize link – if relative, make absolute
        if href.startswith("/"):
            href = "https://www.ird.gov.lk" + href

        records.append({
            "title": title,
            "url": href
        })

    return records

def send_email(subject, body):
    msg = MIMEMultipart()
    msg["From"] = SENDER_EMAIL
    msg["To"] = RECEIVER_EMAIL
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.send_message(msg)

def main():
    print(f"[{datetime.now()}] Checking IRD News & Notices...")
    news = fetch_latest_news()

    if not news:
        print("No news found with selector.")
        return

    # Load old
    old_titles = set()
    if os.path.exists(STORED_FILE):
        with open(STORED_FILE, "r", encoding="utf-8") as f:
            for ln in f:
                old_titles.add(ln.strip())

    # Filter new items
    new_items = [item for item in news if item["title"] not in old_titles]

    if new_items:
        print(f"Found {len(new_items)} new items.")
        # Format email body
        body_lines = []
        for it in new_items:
            body_lines.append(f"{it['title']}\n{it['url']}\n")
        body = "\n".join(body_lines)

        send_email("New IRD Announcement(s)", body)

        # Update stored list (we write all fetched titles for next time)
        with open(STORED_FILE, "w", encoding="utf-8") as f:
            for it in news:
                f.write(it["title"] + "\n")
    else:
        print("No new announcements since last check.")

if __name__ == "__main__":
    main()
