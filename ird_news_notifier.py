import requests
from bs4 import BeautifulSoup
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, date, timezone
from datetime import datetime
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

URL = "https://www.ird.gov.lk/en/sitepages/News%20and%20Notices.aspx"
SENDER_EMAIL = os.getenv("SENDER_EMAIL")
RECEIVER_EMAIL = os.getenv("RECEIVER_EMAIL")
APP_PASSWORD = os.getenv("APP_PASSWORD")
STORED_FILE = "last_news_date.txt"


def fetch_ird_news():
    response = requests.get(URL, verify=False)  # temporarily ignore SSL error
    soup = BeautifulSoup(response.text, "html.parser")

    # Find the news table
    news_table = soup.find("table", class_="news-table")
    if not news_table:
        print("No news table found. Check the page structure.")
        return []

    rows = news_table.find_all("tr")
    news_list = []
    i = 0
    while i < len(rows):
        # Each news item is in 3 consecutive <tr>: title, link, date
        if i + 2 < len(rows):
            title_tag = rows[i].find("h5")
            link_tag = rows[i + 1].find("a")
            date_tag = rows[i + 2].find("td", class_="td-ntime")

            if title_tag and link_tag and date_tag:
                title = title_tag.get_text(strip=True)
                link = link_tag.get("href", "").strip()
                desc = link_tag.get_text(strip=True)
                date = date_tag.get_text(strip=True)
                news_list.append(
                    {
                        "title": title,
                        "desc": desc,
                        "link": link
                        if link.startswith("http")
                        else f"https://www.ird.gov.lk{link}",
                        "date": date,
                    }
                )
        i += 3
    return news_list


def send_email(subject, body):
    msg = MIMEMultipart()
    msg["From"] = SENDER_EMAIL
    msg["To"] = RECEIVER_EMAIL
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.send_message(msg)


def to_local_date(dt):
    if dt.tzinfo:
        return dt.astimezone().date()  # convert to local timezone then date()
    else:
        return dt.date()  # treat naive as local


if __name__ == "__main__":
    print("[INFO] Fetching IRD news...")
    all_news = fetch_ird_news()

    if not all_news:
        print("No news found.")
    else:
        news_items = [n for n in all_news if n["date"] == "17-10-2025"]
        today = date.today()
        filtered = [it for it in news_items if to_local_date(it["date"]) == today]
        body_lines = []
        for n in news_items:
            body_lines.append(f"{n['date']} - {n['title']}\n{n['desc']}\n{n['link']}\n")

            body = "\n".join(body_lines)
            print(body)
            send_email("🔔 New IRD News/Notices", body)
            print(f"✅ Sent {len(news_items)} new announcements via email.")

        # print(f"\nNews published on 17-10-2025 ({len(filtered_news)} items):\n")
        # for item in filtered_news:
        #     print(f"- {item['title']}")
        #     print(f"  Description: {item['desc']}")
        #     print(f"  Date: {item['date']}")
        #     print(f"  Link: {item['link']}\n")
