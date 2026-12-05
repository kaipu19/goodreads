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

def fetch_new_quote(history):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    # Try up to 5 different random tag/page combinations to find a unique quote
   for _ in range(5):
        tag = random.choice(TAGS)
        page = random.randint(1, 20)
        url = "https://goodreads.com" + tag + "?page=" + str(page)
        
        response = requests.get(url, headers=headers)      
        if response.status_code != 200:
            continue
            
        soup = BeautifulSoup(response.text, "html.parser")
        quote_divs = soup.find_all("div", class_="quoteText")
        random.shuffle(quote_divs) # Shuffle so we don't always pick the top quote
        
        for div in quote_divs:
            # Extract author
            author_tag = div.find("span", class_="authorOrTitle")
            author = author_tag.get_text(strip=True).rstrip(",") if author_tag else "Unknown"
            
            # Extract clean quote text
            raw_text = div.get_text(strip=True)
            quote_text = raw_text.split("―")[0].strip()
            
            # Skip overly long quotes (Discord embed description limit is 4096 chars)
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
                "color": 5814783, # Nice blurple/teal accent
                "footer": {
                    "text": f"— {author}  |  Tag: #{tag}"
                }
            }
        ]
    }
    response = requests.post(WEBHOOK_URL, json=payload)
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
        print("Could not find a unique quote after multiple attempts.")
