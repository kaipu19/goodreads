import os
import json
import random
import hashlib
import requests
from bs4 import BeautifulSoup

# Configuration
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")
TAGS = ["self-improvement", "self-help", "motivation"]
HISTORY_FILE = "posted_quotes.json"

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

def get_quote_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def build_goodreads_url(tag, page):
    parts = ["https:/", "goodreads.com", "quotes", "tag", tag]
    return "/".join(parts) + f"?page={page}"

def fetch_new_quote(history):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    for attempt in range(1, 6):
        tag = random.choice(TAGS)
        page = random.randint(1, 20)
        url = build_goodreads_url(tag, page)
        print(f"Attempt {attempt}: Fetching {url}")

        response = requests.get(url, headers=headers)
        print(f"Status Code: {response.status_code}")
        if response.status_code != 200:
            continue

        soup = BeautifulSoup(response.text, "html.parser")
        quote_divs = soup.find_all("div", class_="quoteText")
        print(f"Found {len(quote_divs)} quotes on page.")
        random.shuffle(quote_divs)

        for div in quote_divs:
            author_tag = div.find("span", class_="authorOrTitle")
            author = author_tag.get_text(strip=True).rstrip(",") if author_tag else "Unknown"

            raw_text = div.get_text(strip=True)
            quote_text = raw_text.split("―")[0].strip()

            if len(quote_text) > 2000:
                continue

            q_hash = get_quote_hash(quote_text)
            if q_hash not in history:
                return quote_text, author, tag, q_hash

    return None, None, None, None

def post_to_discord(quote, author, tag):
    payload = {
        "embeds": [
            {
                "description": f"*{quote}*",
                "color": 5814783,
                "footer": {
                    "text": f"— {author}  |  Tag: #{tag}"
                }
            }
        ]
    }
    response = requests.post(WEBHOOK_URL, json=payload)
    print(f"Discord Webhook Status: {response.status_code}")
    response.raise_for_status()

if __name__ == "__main__":
    if not WEBHOOK_URL:
        raise ValueError("DISCORD_WEBHOOK_URL environment variable is missing.")

    history = load_history()
    quote, author, tag, q_hash = fetch_new_quote(history)

    if quote:
        post_to_discord(quote, author, tag)
        history.append(q_hash)
        save_history(history)
        print(f"Successfully posted quote by {author}.")
    else:
        raise RuntimeError("Could not find a unique quote after 5 attempts.")
