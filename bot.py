import calendar
import os
import sys
import time
from datetime import datetime, timezone
import feedparser
import requests

MAX_AGE_SECONDS = 15 * 60
REQUEST_TIMEOUT = 15
SENT_LINKS_FILE = "sent_links.txt"

RSS_FEEDS = [
    "https://feeds.feedburner.com/venturebeat/SZYF",
    "https://www.artificialintelligence-news.com/feed/",
    "https://openai.com/news/rss.xml",
    "https://huggingface.co/blog/feed.xml",
]


def log(msg: str) -> None:
    print(msg, flush=True)


def load_sent_links(filepath: str) -> set[str]:
    if not os.path.exists(filepath):
        return set()
    with open(filepath, "r", encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip()}


def save_sent_link(filepath: str, link: str) -> None:
    with open(filepath, "a", encoding="utf-8") as f:
        f.write(link + "\n")


def entry_age_seconds(entry) -> float | None:
    parsed = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
    if not parsed:
        return None
    pub_ts = calendar.timegm(parsed)
    now_ts = time.time()
    return now_ts - pub_ts


def fetch_fresh_ai_news(sent_links: set[str]) -> dict | None:
    candidates = []
    for feed_url in RSS_FEEDS:
        try:
            log(f"Checking feed: {feed_url}")
            resp = requests.get(feed_url, timeout=REQUEST_TIMEOUT, headers={"User-Agent": "Mozilla/5.0"})
            resp.raise_for_status()
            feed = feedparser.parse(resp.content)
            for entry in feed.entries[:10]:
                link = (getattr(entry, "link", "") or "").strip()
                title = (getattr(entry, "title", "") or "").strip()
                summary = (getattr(entry, "summary", "") or getattr(entry, "description", "") or "").strip()
                if not link or not title or link in sent_links:
                    continue
                age = entry_age_seconds(entry)
                if age is not None and 0 <= age <= MAX_AGE_SECONDS:
                    candidates.append({
                        "title": title,
                        "summary": summary[:1500],
                        "link": link,
                        "age_sec": age,
                    })
        except Exception as exc:
            log(f"Feed error ({feed_url}): {exc}")

    if not candidates:
        return None
    candidates.sort(key=lambda item: item["age_sec"])
    return candidates[0]


def build_prompt(news_item: dict) -> str:
    return (
        "நீங்கள் ஒரு துல்லியமான தமிழ் செய்தி சுருக்க உதவியாளர்.\n"
        "கீழே உள்ள AI செய்தியை 5 முதல் 10 வரிகளுக்குள் சுத்தமான, எளிமையான தமிழில் சுருக்கமாக எழுதுங்கள்.\n"
        "புதிய தகவல்களைக் கற்பனையாகச் சேர்க்க வேண்டாம்; செய்தியில் உள்ளதை மட்டும் தெளிவாகத் தரவும்.\n\n"
        f"தலைப்பு: {news_item['title']}\n"
        f"விவரம்: {news_item['summary']}\n"
        f"இணைப்பு: {news_item['link']}"
    )


def call_gemini(prompt: str, api_key: str) -> str | None:
    if not api_key:
        return None
    try:
        log("Trying LLM 1: Gemini...")
        from google import genai
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        text = (getattr(response, "text", None) or "").strip()
        if text:
            return text
    except Exception as exc:
        log(f"Gemini failed: {exc}")
    return None


def call_groq(prompt: str, api_key: str) -> str | None:
    if not api_key:
        return None
    try:
        log("Trying LLM 2: Groq...")
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
            },
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        text = (data["choices"][0]["message"]["content"] or "").strip()
        if text:
            return text
    except Exception as exc:
        log(f"Groq failed: {exc}")
    return None


def call_openrouter(prompt: str, api_key: str) -> str | None:
    if not api_key:
        return None
    try:
        log("Trying LLM 3: OpenRouter...")
        resp = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "openrouter/free",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
            },
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        text = (data["choices"][0]["message"]["content"] or "").strip()
        if text:
            return text
    except Exception as exc:
        log(f"OpenRouter failed: {exc}")
    return None


def summarize_in_tamil(news_item: dict) -> str | None:
    prompt = build_prompt(news_item)
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    openrouter_key = os.getenv("OPENROUTER_API_KEY", "").strip()

    for fn, key in [
        (call_gemini, gemini_key),
        (call_groq, groq_key),
        (call_openrouter, openrouter_key),
    ]:
        summary_ta = fn(prompt, key)
        if summary_ta:
            return summary_ta
    return None


def send_telegram_message(text: str, token: str, chat_id: str) -> bool:
    try:
        log("Sending message to Telegram...")
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        resp = requests.post(
            url,
            json={"chat_id": chat_id, "text": text},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        return bool(data.get("ok"))
    except Exception as exc:
        log(f"Telegram send error: {exc}")
        return False


def main() -> int:
    log("Starting AI News Bot single run...")
    token = os.getenv("TELEGRAM_TOKEN", "").strip()
    chat_id = os.getenv("CHAT_ID", "").strip()

    if not token or not chat_id:
        log("ERROR: TELEGRAM_TOKEN or CHAT_ID is missing.")
        return 1

    sent_links = load_sent_links(SENT_LINKS_FILE)
    news_item = fetch_fresh_ai_news(sent_links)

    if not news_item:
        log("No new AI news published within the last 15 minutes.")
        return 0

    log(f"Found fresh news ({int(news_item['age_sec'])}s old): {news_item['title']}")
    tamil_summary = summarize_in_tamil(news_item)

    if not tamil_summary:
        log("ERROR: All 3 LLMs failed to generate Tamil summary.")
        return 1

    message = f"🤖 AI செய்தி சுருக்கம்\n\n{tamil_summary}\n\n🔗 மூலம்: {news_item['link']}"
    if send_telegram_message(message, token, chat_id):
        save_sent_link(SENT_LINKS_FILE, news_item["link"])
        log("SUCCESS: Message delivered and link recorded.")
        return 0

    log("ERROR: Failed to deliver Telegram message.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
