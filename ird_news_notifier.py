import requests
from bs4 import BeautifulSoup
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import time
from dateutil import parser as dateparser  # pip install python-dateutil
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
BASE = "https://www.ird.gov.lk"  # replace with the real IRD News URL
LISTING_URL = BASE + "/en/sitepages/News%20and%20Notices.aspx"  # adjust to the site’s news/archive listing URL

SENDER_EMAIL = os.getenv("SENDER_EMAIL")
RECEIVER_EMAIL = os.getenv("RECEIVER_EMAIL")
APP_PASSWORD = os.getenv("APP_PASSWORD")
STORED_FILE = "last_news_date.txt"
TARGET_DATE = datetime(2025, 10, 17).date()

HEADERS = {
    "User-Agent": "MyScraper/1.0 (+https://your-org.example/contact)",
}

TARGET_DATE = datetime(2025, 10, 17).date()

def fetch(url):
    resp = requests.get(url, headers=HEADERS, verify=False, timeout=15)
    resp.raise_for_status()
    return resp.text

def parse_listing(html):
    soup = BeautifulSoup(html, "html.parser")
    # Find article nodes. You must adapt the selector to the IRD site structure.
    # e.g., articles = soup.select("article.news-item")
    articles = soup.select(".news-item")  # example selector; change as needed
    results = []
    print(articles)
    for a in articles:
        # Adapt child selectors to the site's HTML
        title_tag = a.select_one(".title") or a.select_one("h2 a")
        link_tag = title_tag.select_one("a") if title_tag and title_tag.name != "a" else title_tag
        date_tag = a.select_one(".date") or a.select_one(".meta time")

        title = title_tag.get_text(strip=True) if title_tag else None
        url = (link_tag["href"] if link_tag and link_tag.has_attr("href") else None)
        if url and url.startswith("/"):
            url = BASE + url

        # Parse date text into a date object
        date_text = date_tag.get_text(strip=True) if date_tag else None
        published = None
        if date_text:
            try:
                published = dateparser.parse(date_text, dayfirst=True).date()
            except Exception:
                published = None

        results.append({"title": title, "url": url, "date": published})
    return results

def find_articles_for_date():
    html = fetch(LISTING_URL)
    items = parse_listing(html)

    # If listing paginates, iterate pages (not shown). Filter by target date:
    matched = [it for it in items if it["date"] == TARGET_DATE]
    return matched

if __name__ == "__main__":
    matches = find_articles_for_date()
    if not matches:
        print("No matches found on the listing page. Try paginating or checking article pages.")
    else:
        for m in matches:
            print(m["date"], m["title"], m["url"])
