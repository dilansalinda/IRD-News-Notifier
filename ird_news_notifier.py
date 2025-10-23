import requests
from bs4 import BeautifulSoup
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, date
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
                # .replace() is added to clean up potential non-breaking spaces
                date_str = date_tag.get_text(strip=True).replace("\r", "").replace("\n", "").strip()
                news_list.append(
                    {
                        "title": title,
                        "desc": desc,
                        "link": link
                        if link.startswith("http")
                        else f"https://www.ird.gov.lk{link}",
                        "date": date_str,  # Store the date as a string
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
    print(f"✅ Email sent to {RECEIVER_EMAIL}")


# The to_local_date function is no longer needed and has been removed.

if __name__ == "__main__":
    print("[INFO] Fetching IRD news...")
    all_news = fetch_ird_news()

    if not all_news:
        print("No news found.")
    else:
        today = date.today()
        todays_news = []

        # Filter for news items published today
        for item in all_news:
            try:
                # Convert the date string (e.g., "17-10-2025") to a date object
                item_date = datetime.strptime(item["date"], "%d-%m-%Y").date()
                
                # Compare the item's date object to today's date object
                if item_date == today:
                    todays_news.append(item)
            except ValueError:
                # Handle any items that don't have a parseable date
                print(f"[WARN] Skipping item with unparseable date: {item['date']}")
                
        if not todays_news:
            print(f"No new news found for today ({today}).")
        else:
            print(f"Found {len(todays_news)} new items for today ({today}):")
            body_lines = []
            
            # 1. Build the *entire* email body first
            for n in todays_news:
                print(f"  - {n['title']}")
                body_lines.append(f"{n['date']} - {n['title']}\n{n['desc']}\n{n['link']}\n")

            # 2. Join all news items into a single string
            body = "\n".join(body_lines)
            
            # 3. Send *one* email with all of today's news
            print("\n[INFO] Sending email...")
            send_email("🔔 New IRD News/Notices", body)