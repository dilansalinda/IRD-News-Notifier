import requests
from bs4 import BeautifulSoup

URL = "https://www.ird.gov.lk/en/sitepages/News%20and%20Notices.aspx"

def fetch_ird_news():
    response = requests.get(URL, verify=False)  # temporarily ignore SSL error
    soup = BeautifulSoup(response.text, "html.parser")
    print(response)
    # Find the news table
    news_table = soup.find("table", class_="news-table")
    if not news_table:
        print("No news table found. Check the page structure.")
        return []
    print(news_table)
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
                news_list.append({
                    "title": title,
                    "desc": desc,
                    "link": link if link.startswith("http") else f"https://www.ird.gov.lk{link}",
                    "date": date
                })
        i += 3
    return news_list


if __name__ == "__main__":
    print("[INFO] Fetching IRD news...")
    all_news = fetch_ird_news()

    if not all_news:
        print("No news found.")
    else:
        filtered_news = [n for n in all_news if n["date"] == "17-10-2025"]
        print(f"\nNews published on 17-10-2025 ({len(filtered_news)} items):\n")
        for item in filtered_news:
            print(f"- {item['title']}")
            print(f"  Description: {item['desc']}")
            print(f"  Date: {item['date']}")
            print(f"  Link: {item['link']}\n")
