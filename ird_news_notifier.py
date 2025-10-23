import requests
from bs4 import BeautifulSoup
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

URL = "https://www.ird.gov.lk/en/sitepages/News%20and%20Notices.aspx"
SENDER_EMAIL = os.getenv("SENDER_EMAIL")
RECEIVER_EMAIL = os.getenv("RECEIVER_EMAIL")
APP_PASSWORD = os.getenv("APP_PASSWORD")
STORED_FILE = "last_news_date.txt"


def fetch_latest_news():
    resp = requests.get(URL, verify=False, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    table = soup.find("table", {"class": "news-table"})
    if not table:
        print("❌ Could not find news table.")
        return []

    rows = table.find_all("tr")
    records = []

    # Parse rows in groups of 3 (title, description+link, date)
    for i in range(0, len(rows), 3):
        try:
            title_tag = rows[i].find("h5")
            link_tag = rows[i + 1].find("a", href=True)
            desc_tag = rows[i + 1].find("p")
            date_tag = rows[i + 2].find("td", {"class": "td-ntime"})

            if not (title_tag and link_tag and date_tag):
                continue

            title = title_tag.get_text(strip=True)
            desc = desc_tag.get_text(strip=True) if desc_tag else ""
            date = date_tag.get_text(strip=True)
            url = link_tag["href"].strip()

            if not url.startswith("http"):
                url = "https://www.ird.gov.lk" + url

            records.append({
                "title": title,
                "description": desc,
                "date": date,
                "url": url
            })
        except Exception:
            continue

    # Sort newest first
    # return sorted(records, key=lambda x: datetime.strptime(x["date"], "%d-%m-%Y"), reverse=True)
        return records

def send_email(subject, body):
    msg = MIMEMultipart()
    msg["From"] = SENDER_EMAIL
    msg["To"] = RECEIVER_EMAIL
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.send_message(msg)


def main():
    print(f"[{datetime.now()}] Checking IRD News & Notices...")
    news_items = fetch_latest_news()

    if not news_items:
        print("No news found.")
        return

    # Read last date
    last_date = None
    if os.path.exists(STORED_FILE):
        with open(STORED_FILE, "r") as f:
            last_date = f.read().strip()

    new_items = []
    for item in news_items:
        if last_date is None or item["date"] > last_date:
            new_items.append(item)

    if not new_items:
        print("No new news since last run.")
        return

    body_lines = []
    for n in new_items:
        body_lines.append(f"{n['date']} - {n['title']}\n{n['description']}\n{n['url']}\n")

    body = "\n".join(body_lines)

    send_email("🔔 New IRD News/Notices", body)
    print(f"✅ Sent {len(new_items)} new announcements via email.")

    # Update last date
    latest_date = news_items[0]["date"]
    with open(STORED_FILE, "w") as f:
        f.write(latest_date)


if __name__ == "__main__":
    main()
