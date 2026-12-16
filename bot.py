import os
import time
import feedparser
import requests
from google import genai

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

client = genai.Client(api_key=GEMINI_API_KEY)

RSS_FEEDS = [
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
    "https://venturebeat.com/category/ai/feed/"
]

sent_links = set()

def summarize_and_translate(title, summary):
    prompt = f"""
    கீழே உள்ள தொழில்நுட்பச் செய்தியைப் படித்து, அதன் அசல் கருத்து (content) சற்றும் மாறாமல் தமிழில் சுருக்கமாகத் தரவும்.
    
    விதிமுறைகள்:
    1. செய்திக்கு மிகப் பொருத்தமான, கவர்ச்சிகரமான ஒரு தலைப்பை (Heading) முதலில் **Bold** எழுத்துக்களில் கொடுக்கவும்.
    2. அதற்கடுத்து செய்தியின் சாராம்சத்தை 3 முதல் 4 வரிகளுக்குள் தெளிவான, எளிய தமிழில் சுருக்கமாக எழுதவும்.
    3. AI Agents, Automation போன்ற தொழில்நுட்பச் சொற்களைத் தேவைக்கேற்ப ஆங்கிலத்திலேயே பயன்படுத்தலாம்.
    
    தலைப்பு: {title}
    விவரம்: {summary}
    """
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    return response.text

def send_telegram_message(text, link):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    message = f"{text}\n\n🔗 முழு விவரம்: {link}"
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }
    requests.post(url, json=payload)

def check_news():
    for feed_url in RSS_FEEDS:
        feed = feedparser.parse(feed_url)
        for entry in feed.entries[:2]:
            if entry.link not in sent_links:
                sent_links.add(entry.link)
                try:
                    tamil_news = summarize_and_translate(entry.title, entry.get("summary", ""))
                    send_telegram_message(tamil_news, entry.link)
                    time.sleep(5)
                except Exception as e:
                    print(f"Error: {e}")

if __name__ == "__main__":
    print("AI News Bot இயங்கத் தொடங்கிவிட்டது...")
    while True:
        check_news()
        time.sleep(900)